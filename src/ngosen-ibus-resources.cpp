/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-resources.h"

#include "ngosen-ibus-app-modes.h"
#include "ngosen-ibus-sources.h"
#include "bamboo-core.h"
#include "ngosen-log.h"

#include <cstdlib>
#include <filesystem>
#include <fcntl.h>

namespace ngosen {

    namespace {

        uintptr_t newMacroTable(const std::vector<KeymapEntry>& macros) {
            std::vector<char*> definition;
            definition.reserve((macros.size() * 2) + 1);
            for (const auto& macro : macros) {
                // The C API takes char** but does not write through it.
                definition.push_back(const_cast<char*>(macro.key.data()));   //NOLINT
                definition.push_back(const_cast<char*>(macro.value.data())); //NOLINT
            }
            definition.push_back(nullptr);
            return NewMacroTable(definition.data());
        }

        std::vector<KeymapEntry> readList(const std::string& path, const char* name) {
            std::string text;
            return readFile(path, text) ? iniList(parseIni(text), name) : std::vector<KeymapEntry>{};
        }

        uintptr_t openDictionaryAt(const std::string& path) {
            const int fd = ::open(path.c_str(), O_RDONLY | O_CLOEXEC);
            return fd != -1 ? NewDictionary(static_cast<uintptr_t>(fd)) : 0;
        }

        // Editors and atomic saves also leave temporary files there.
        bool isSettingsFile(GFile* file) {
            if (file == nullptr)
                return false;
            gchar*     name  = g_file_get_basename(file);
            const bool known = g_strcmp0(name, "ngosen.conf") == 0 || g_strcmp0(name, "ngosen-macro-table.conf") == 0 || g_strcmp0(name, "ngosen-custom-keymap.conf") == 0 ||
                g_strcmp0(name, "ngosen-emoji-words.conf") == 0 || g_strcmp0(name, "vietnamese.cm.dict") == 0;
            g_free(name);
            return known;
        }

        bool isNamed(GFile* file, const char* wanted) {
            if (file == nullptr)
                return false;
            gchar*     name  = g_file_get_basename(file);
            const bool named = g_strcmp0(name, wanted) == 0;
            g_free(name);
            return named;
        }

        // One file per run of ibus-ngosen-toggle, so two quick presses are two requests.
        bool isToggleName(const char* name) {
            return g_strcmp0(name, "toggle") == 0 || g_str_has_prefix(name, "toggle-");
        }

        // One file per run of ibus-ngosen-save-log; the engine answers in a saved-log- file with the same suffix.
        bool isSaveLogName(const char* name) {
            return g_str_has_prefix(name, "save-log-");
        }

        bool isSaveLogReply(const char* name) {
            return g_str_has_prefix(name, "saved-log-");
        }

        void onDirChanged(GFileMonitor* /*monitor*/, GFile* file, GFile* other, GFileMonitorEvent /*event*/, gpointer resources) {
            if (isSettingsFile(file) || isSettingsFile(other))
                static_cast<IBusResources*>(resources)->noticeChange();
        }

        void onStateChanged(GFileMonitor* /*monitor*/, GFile* file, GFile* other, GFileMonitorEvent /*event*/, gpointer resources) {
            auto* self = static_cast<IBusResources*>(resources);
            if (isNamed(file, "english") || isNamed(other, "english"))
                self->noticeEnglishChange();
            // Created in place, or renamed into place from a temporary name.
            for (GFile* named : {file, other}) {
                if (named == nullptr)
                    continue;
                gchar* name = g_file_get_basename(named);
                gchar* path = g_file_get_path(named);
                if (isToggleName(name))
                    self->noticeToggleRequest(path);
                else if (isSaveLogName(name))
                    self->noticeSaveLogRequest(path);
                g_free(path);
                g_free(name);
            }
        }

        GFileMonitor* watchDirectory(const std::string& path, GCallback onChanged, IBusResources* resources) {
            GFile*        dir     = g_file_new_for_path(path.c_str());
            GFileMonitor* monitor = g_file_monitor_directory(dir, G_FILE_MONITOR_WATCH_MOVES, nullptr, nullptr);
            g_object_unref(dir);
            if (monitor != nullptr)
                g_signal_connect(monitor, "changed", onChanged, resources);
            return monitor;
        }

        // Without the list the core types as it did before the list existed.
        uintptr_t openWordList(const std::string& path) {
            const int       fd   = ::open(path.c_str(), O_RDONLY | O_CLOEXEC);
            const uintptr_t list = fd != -1 ? NewWordList(static_cast<uintptr_t>(fd)) : 0;
            if (list == 0)
                NGOSEN_WARN("No word list at " + path);
            return list;
        }

    } // namespace

    IBusResources::IBusResources(SettingsPaths paths) : paths_(std::move(paths)) {
        Init();
        prepareSettings(paths_);
        load();
        // The lists change only with the package, so a settings reload keeps them.
        englishWords_ = openWordList(bundledEnglishWordsFile());
        keepWords_    = openWordList(bundledKeepWordsFile());
        dropDuplicateLayoutOnce(paths_, !settings().toggleKeys.empty(), gnomeInputSources());
        monitor_ = watchDirectory(paths_.configDir, G_CALLBACK(onDirChanged), this);
        // GLib notices a folder created later only seconds after, missing a file written at once.
        g_mkdir_with_parents(paths_.dataDir.c_str(), 0700);
        dataMonitor_ = watchDirectory(paths_.dataDir, G_CALLBACK(onDirChanged), this);
        // The settings window restores the language by writing the marker.
        g_mkdir_with_parents(paths_.stateDir.c_str(), 0700);
        // Requests and answers left while the engine was not running are stale.
        std::error_code error;
        for (const auto& entry : std::filesystem::directory_iterator(paths_.stateDir, error)) {
            const std::string name = entry.path().filename().string();
            if (isToggleName(name.c_str()) || isSaveLogName(name.c_str()) || isSaveLogReply(name.c_str()))
                std::filesystem::remove(entry.path(), error);
        }
        stateMonitor_ = watchDirectory(paths_.stateDir, G_CALLBACK(onStateChanged), this);
    }

    IBusResources::~IBusResources() {
        for (GFileMonitor* monitor : {monitor_, dataMonitor_, stateMonitor_}) {
            if (monitor != nullptr)
                g_object_unref(monitor);
        }
        DeleteObject(macroTable_);
        DeleteObject(dictionary_);
        DeleteObject(englishWords_);
        DeleteObject(keepWords_);
    }

    void IBusResources::noticeChange() {
        changed_ = true;
        if (onChange_)
            onChange_();
    }

    void IBusResources::noticeEnglishChange() {
        englishChanged_ = true;
        if (onChange_)
            onChange_();
    }

    void IBusResources::noticeToggleRequest(const std::string& path) {
        if (onToggleRequest_)
            onToggleRequest_(path);
    }

    void IBusResources::noticeSaveLogRequest(const std::string& path) {
        if (onSaveLogRequest_)
            onSaveLogRequest_(path);
    }

    bool IBusResources::takeEnglishChange() {
        const bool changed = englishChanged_;
        englishChanged_    = false;
        return changed;
    }

    void IBusResources::reloadIfChanged() {
        if (!changed_)
            return;
        changed_ = false;
        load();
        ++generation_;
        NGOSEN_INFO("Settings reloaded");
    }

    bool IBusResources::saveSetting(const std::string& key, const std::string& value, IBusSettings& saved) const {
        std::string text;
        // A deleted file comes back whole, so the settings window still finds every key.
        if (!readFile(paths_.settingsFile(), text))
            text = settingsText(settings_);
        text = withSetting(text, key, value);
        if (!writeFileAtomically(paths_.settingsFile(), text))
            return false;
        saved = readSettings(parseIni(text));
        return true;
    }

    IBusSettings IBusResources::savedSettings() const {
        std::string text;
        return readFile(paths_.settingsFile(), text) ? readSettings(parseIni(text)) : settings_;
    }

    void IBusResources::load() {
        std::string text;
        settings_ = readFile(paths_.settingsFile(), text) ? readSettings(parseIni(text)) : defaultSettings();
        keymap_   = readList(paths_.keymapFile(), "CustomKeymap");
        if (readFile(paths_.emojiWordsFile(), text))
            settings_.options.emojiWordEdits = emojiWordEdits(parseIni(text));
        // An engine keeps its own reference to the tables, so the old handles can go now.
        DeleteObject(macroTable_);
        DeleteObject(dictionary_);
        macroTable_ = newMacroTable(readList(paths_.macroFile(), "Macro"));
        dictionary_ = openDictionary();
        loadWebTerminalApps(readWebTerminalApps(paths_.webTerminalAppsFile()));
    }

    // Deleting the file makes Ngó Sen learn these apps again.
    void IBusResources::webTerminalAppsChanged() {
        if (!writeWebTerminalApps(paths_.webTerminalAppsFile(), webTerminalApps_))
            NGOSEN_WARN("Could not save the apps with an xterm.js terminal");
    }

    std::string bundledDictionaryFile() {
        // Lets the tests run the engine from the build tree.
        const char* override = std::getenv("NGOSEN_IBUS_DICTIONARY");
        return override != nullptr ? override : NGOSEN_IBUS_DICTIONARY;
    }

    std::string bundledEnglishWordsFile() {
        const char* override = std::getenv("NGOSEN_IBUS_ENGLISH_WORDS");
        return override != nullptr ? override : NGOSEN_IBUS_ENGLISH_WORDS;
    }

    std::string bundledKeepWordsFile() {
        const char* override = std::getenv("NGOSEN_IBUS_KEEP_WORDS");
        return override != nullptr ? override : NGOSEN_IBUS_KEEP_WORDS;
    }

    // The user's dictionary only with the custom dictionary on, as the fcitx5 edition does. The
    // restore of invalid words reads the packaged one otherwise.
    uintptr_t IBusResources::openDictionary() const {
        if (settings_.enableDictionary) {
            if (const uintptr_t dictionary = openDictionaryAt(paths_.dictionaryFile())) {
                NGOSEN_INFO("Dictionary: " + paths_.dictionaryFile());
                return dictionary;
            }
        }
        const std::string path       = bundledDictionaryFile();
        const uintptr_t   dictionary = openDictionaryAt(path);
        if (dictionary != 0)
            NGOSEN_INFO("Dictionary: " + path);
        else
            NGOSEN_WARN("No dictionary at " + path);
        return dictionary;
    }

} // namespace ngosen
