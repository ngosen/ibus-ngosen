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

#include <algorithm>
#include <cstdlib>
#include <cstring>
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

        // The settings window asks about Đoán dấu and the chat abbreviations; the engine answers in an
        // answer- file with the same suffix.
        // A name with a dot is a writer's copy still being written, such as ask-1.tmp before its rename.
        bool isAskName(const char* name) {
            return g_str_has_prefix(name, "ask-") && std::strchr(name, '.') == nullptr;
        }

        bool isAnswerName(const char* name) {
            return g_str_has_prefix(name, "answer-");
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
                else if (isAskName(name))
                    self->noticeAsk(path);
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

        uintptr_t openShorthand(const std::string& path) {
            const int       fd    = ::open(path.c_str(), O_RDONLY | O_CLOEXEC);
            const uintptr_t table = fd != -1 ? NewShorthand(static_cast<uintptr_t>(fd)) : 0;
            if (table == 0)
                NGOSEN_WARN("No chat abbreviations at " + path);
            return table;
        }

        // Owns a string the core allocated.
        std::string takeText(char* text) {
            std::string result = text != nullptr ? text : "";
            free(text); //NOLINT
            return result;
        }

        // Saving after every word would wear out the disk for little.
        constexpr guint SaveEverySeconds = 5 * 60;

    } // namespace

    IBusResources::IBusResources(SettingsPaths paths) : paths_(std::move(paths)) {
        Init();
        prepareSettings(paths_);
        load();
        // The lists change only with the package, so a settings reload keeps them.
        englishWords_  = openWordList(bundledEnglishWordsFile());
        keepWords_     = openWordList(bundledKeepWordsFile());
        chatShorthand_ = openShorthand(bundledChatShorthandFile());
        // Read once: a count the file could not take is still held here.
        if (chatShorthand_ != 0)
            ShorthandKeepIn(chatShorthand_, (paths_.dataDir + "/kept-chat-shorthand").c_str());
        dropDuplicateLayoutOnce(paths_, !settings().toggleKeys.empty(), gnomeInputSources());
        monitor_ = watchDirectory(paths_.configDir, G_CALLBACK(onDirChanged), this);
        // GLib notices a folder created later only seconds after, missing a file written at once.
        g_mkdir_with_parents(paths_.dataDir.c_str(), 0700);
        dataMonitor_ = watchDirectory(paths_.dataDir, G_CALLBACK(onDirChanged), this);
        applyDiacriticsOptions();
        // The settings window restores the language by writing the marker.
        g_mkdir_with_parents(paths_.stateDir.c_str(), 0700);
        // Requests and answers left while the engine was not running are stale.
        std::error_code error;
        for (const auto& entry : std::filesystem::directory_iterator(paths_.stateDir, error)) {
            const std::string name = entry.path().filename().string();
            if (isToggleName(name.c_str()) || isSaveLogName(name.c_str()) || isSaveLogReply(name.c_str()) || isAskName(name.c_str()) || isAnswerName(name.c_str()))
                std::filesystem::remove(entry.path(), error);
        }
        stateMonitor_ = watchDirectory(paths_.stateDir, G_CALLBACK(onStateChanged), this);
    }

    IBusResources::~IBusResources() {
        for (GFileMonitor* monitor : {monitor_, dataMonitor_, stateMonitor_}) {
            if (monitor != nullptr)
                g_object_unref(monitor);
        }
        if (saveTimer_ != 0)
            g_source_remove(saveTimer_);
        saveLearnedNow();
        DeleteObject(diacritics_);
        DeleteObject(chatShorthand_);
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
        applyDiacriticsOptions();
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

    // The fcitx5 edition keeps its table there too, so a table the user put there serves both.
    void IBusResources::openDiacritics(bool evenIfOff) {
        if (diacritics_ != 0 || (!settings_.options.usesDiacritics() && !evenIfOff))
            return;
        // What the user typed is learned there; keep it from other users.
        g_mkdir_with_parents(paths_.dataDir.c_str(), 0700);
        std::string     table = paths_.dataDir + "/diacritics.timsen";
        std::error_code error;
        if (!std::filesystem::exists(table, error))
            table = bundledDiacriticsFile();
        diacriticsTable_          = table;
        const std::string extras  = extrasBesideTable(settings_.options.guessSayings);
        const std::string learned = paths_.dataDir + "/learned-diacritics";
        diacritics_               = DiacriticsOpen(table.c_str(), extras.c_str(), learned.c_str());
        if (diacritics_ == 0) {
            NGOSEN_WARN("Đoán dấu has no table: put one at " + paths_.dataDir + "/diacritics.timsen");
            return;
        }
        if (const std::string problem = takeText(DiacriticsProblem(diacritics_)); !problem.empty())
            NGOSEN_WARN("Đoán dấu could not read what it learned, so it learns nothing new: " + problem);
        // The fcitx5 edition reads the same file, beside the learned one.
        if (const std::string error = takeText(DiacriticsLoadMine(diacritics_)); !error.empty())
            NGOSEN_WARN("Đoán dấu could not read your own words: " + error);
        saveTimer_ = g_timeout_add_seconds(
            SaveEverySeconds,
            +[](gpointer data) -> gboolean {
                DiacriticsSave(static_cast<IBusResources*>(data)->diacritics_, 0);
                return G_SOURCE_CONTINUE;
            },
            this);
    }

    // Opened once and kept when turned off: the table is read whole, and a field may still hold it.
    void IBusResources::applyDiacriticsOptions() {
        const Options& o = settings_.options;
        openDiacritics(false);
        if (diacritics_ != 0) {
            // Kept open while Đoán dấu is off, so it learns nothing then either.
            DiacriticsSetLearning(diacritics_, o.learnsWords() ? 1 : 0);
            static constexpr uint8_t timesToKeep[] = {1, 2, 3};
            DiacriticsSetKeptAfter(diacritics_, timesToKeep[std::clamp(o.keepAfter, 0, 2)]);
            const std::string extras = extrasBesideTable(o.guessSayings);
            if (DiacriticsSetExtras(diacritics_, extras.c_str()) == 0) {
                NGOSEN_WARN("Đoán dấu could not load " + extras);
                DiacriticsSetExtras(diacritics_, extrasBesideTable(false).c_str());
            }
        }
        if (chatShorthand_ != 0)
            ShorthandSetLearning(chatShorthand_, o.learnDiacritics ? 1 : 0);
    }

    std::string IBusResources::extrasBesideTable(bool sayings) const {
        if (diacriticsTable_.empty())
            return "";
        // Only lists beside the table: a list made for another table can give marks it never had.
        // The sayings file holds the names too.
        return std::filesystem::path(diacriticsTable_).replace_filename(sayings ? "diacritics.sayings" : "diacritics.names").string();
    }

    uintptr_t IBusResources::selectionDiacritics() {
        // Tried once, so a missing table is not read again at every selection.
        if (diacritics_ == 0 && !selectionTableTried_) {
            selectionTableTried_ = true;
            openDiacritics(true);
            // Opened for a selection while Đoán dấu is off: it learns nothing until it is on.
            if (diacritics_ != 0)
                DiacriticsSetLearning(diacritics_, settings_.options.learnsWords() ? 1 : 0);
        }
        return diacritics_;
    }

    // The request holds a command and, after a newline, its argument. The answer holds a status, a
    // newline, then the text: the settings window reads what the fcitx5 edition returns over D-Bus.
    void IBusResources::noticeAsk(const std::string& path) {
        std::string request;
        // Each request is a file; later events for the same one find it gone.
        std::error_code error;
        if (!readFile(path, request) || !std::filesystem::remove(path, error))
            return;
        const size_t                        split    = request.find('\n');
        const std::string                   command  = request.substr(0, split);
        const std::string                   argument = split == std::string::npos ? "" : request.substr(split + 1);
        std::pair<std::string, std::string> answer{"unknown", ""};
        const auto                          boolText = [](bool ok) { return std::string(ok ? "true" : "false"); };
        if (command == "DiacriticsStatus") {
            answer = diacriticsStatus();
        } else if (command == "SaveLearned") {
            answer = saveLearned();
        } else if (command == "ForgetLearned") {
            const auto [ok, why] = forgetLearned();
            answer               = {boolText(ok), why};
        } else if (command == "LearnedCorrections") {
            const auto [ok, list] = learnedCorrections();
            answer                = {boolText(ok), list};
        } else if (command == "DropCorrection") {
            answer = dropCorrection(argument);
        } else if (command == "LearnedNewWords") {
            const auto [ok, list] = learnedNewWords();
            answer                = {boolText(ok), list};
        } else if (command == "ForgetLearnedWord") {
            answer = forgetLearnedWord(argument);
        } else if (command == "ImportLearned") {
            answer = importLearned(argument);
        } else if (command == "ReloadMyWords") {
            answer = reloadMyWords();
        } else if (command == "ChatShorthandList") {
            answer = {"true", chatShorthandList()};
        } else if (command == "ExpandShorthandAgain") {
            const auto [ok, why] = expandShorthandAgain(argument);
            answer               = {boolText(ok), why};
        } else {
            NGOSEN_WARN("Unknown request from the settings window: " + command);
        }
        const std::filesystem::path asked(path);
        const std::filesystem::path reply = asked.parent_path() / ("answer-" + asked.filename().string().substr(sizeof("ask-") - 1));
        const std::string           text  = answer.first + '\n' + answer.second;
        GError*                     write = nullptr;
        if (!g_file_set_contents_full(reply.c_str(), text.data(), static_cast<gssize>(text.size()), G_FILE_SET_CONTENTS_CONSISTENT, 0600, &write)) {
            NGOSEN_WARN(std::string("Cannot answer the settings window: ") + write->message);
            g_error_free(write);
        }
    }

    void IBusResources::saveLearnedNow() {
        if (diacritics_ != 0)
            DiacriticsSave(diacritics_, 1);
    }

    std::pair<std::string, std::string> IBusResources::diacriticsStatus() const {
        if (diacritics_ == 0)
            return {settings_.options.usesDiacritics() ? "missing" : "off", ""};
        return {"loaded", takeText(DiacriticsProblem(diacritics_))};
    }

    std::pair<std::string, std::string> IBusResources::saveLearned() {
        uint8_t           written = 0;
        const std::string error   = takeText(DiacriticsSaveNow(diacritics_, &written));
        if (!error.empty()) {
            NGOSEN_WARN("Could not save what Đoán dấu learned: " + error);
            return {"failed", error};
        }
        return {written != 0 ? "saved" : "unchanged", ""};
    }

    std::pair<bool, std::string> IBusResources::forgetLearned() {
        // Kept while Đoán dấu is off, and saved at exit, so it must forget too.
        const std::string learned = paths_.dataDir + "/learned-diacritics";
        const std::string error   = takeText(diacritics_ != 0 ? DiacriticsForget(diacritics_) : DiacriticsRemoveFiles(learned.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not forget what Đoán dấu learned: " + error);
            return {false, error};
        }
        const std::string kept      = paths_.dataDir + "/kept-chat-shorthand";
        const std::string keptError = takeText(chatShorthand_ != 0 ? ShorthandForget(chatShorthand_) : ShorthandRemoveFile(kept.c_str()));
        if (!keptError.empty()) {
            NGOSEN_WARN("Could not forget the chat abbreviations kept as typed: " + keptError);
            return {false, keptError};
        }
        NGOSEN_INFO("Đoán dấu forgot what it learned.");
        return {true, ""};
    }

    std::pair<bool, std::string> IBusResources::learnedCorrections() const {
        if (diacritics_ == 0)
            return {false, ""};
        return {true, takeText(DiacriticsCorrections(diacritics_))};
    }

    std::pair<std::string, std::string> IBusResources::dropCorrection(const std::string& typed) {
        if (diacritics_ == 0)
            return {"closed", ""};
        const std::string error = takeText(DiacriticsDropCorrection(diacritics_, typed.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not drop a learned correction: " + error);
            return {"failed", error};
        }
        return {"dropped", ""};
    }

    std::pair<bool, std::string> IBusResources::learnedNewWords() const {
        if (diacritics_ == 0)
            return {false, ""};
        return {true, takeText(DiacriticsNewWords(diacritics_))};
    }

    std::pair<std::string, std::string> IBusResources::forgetLearnedWord(const std::string& word) {
        if (diacritics_ == 0)
            return {"closed", ""};
        const std::string error = takeText(DiacriticsForgetWord(diacritics_, word.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not forget a learned word: " + error);
            return {"failed", error};
        }
        return {"forgotten", ""};
    }

    std::pair<std::string, std::string> IBusResources::importLearned(const std::string& text) {
        if (diacritics_ == 0)
            return {"closed", ""};
        const std::string error = takeText(DiacriticsTakeIn(diacritics_, text.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not import what Đoán dấu learned: " + error);
            return {"failed", error};
        }
        return {"imported", ""};
    }

    std::pair<std::string, std::string> IBusResources::reloadMyWords() {
        if (diacritics_ == 0)
            return {"closed", ""};
        const std::string error = takeText(DiacriticsLoadMine(diacritics_));
        if (!error.empty()) {
            NGOSEN_WARN("Could not read your own words: " + error);
            return {"failed", error};
        }
        return {"loaded", ""};
    }

    std::string IBusResources::chatShorthandList() const {
        return chatShorthand_ != 0 ? takeText(ShorthandList(chatShorthand_)) : "";
    }

    std::pair<bool, std::string> IBusResources::expandShorthandAgain(const std::string& key) {
        const std::string error = takeText(ShorthandExpandAgain(chatShorthand_, key.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not expand a chat abbreviation again: " + error);
            return {false, error};
        }
        return {true, ""};
    }

    void IBusResources::awaitShorthandUse() {
        if (chatShorthand_ != 0)
            ShorthandAwaitUse(chatShorthand_);
    }

    std::string IBusResources::takeFirstShorthandUse() {
        return chatShorthand_ != 0 ? takeText(ShorthandTakeFirstUse(chatShorthand_)) : "";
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

    std::string bundledDiacriticsFile() {
        const char* override = std::getenv("NGOSEN_IBUS_DIACRITICS");
        return override != nullptr ? override : NGOSEN_IBUS_DIACRITICS;
    }

    std::string bundledChatShorthandFile() {
        const char* override = std::getenv("NGOSEN_IBUS_CHAT_SHORTHAND");
        return override != nullptr ? override : NGOSEN_IBUS_CHAT_SHORTHAND;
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
