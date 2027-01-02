/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-resources.h"

#include "ngosen-ibus-announce.h"
#include "ngosen-ibus-app-modes.h"
#include "ngosen-ibus-host.h"
#include "ngosen-ibus-i18n.h"
#include "ngosen-ibus-program-name.h"
#include "ngosen-ibus-sources.h"
#include "bamboo-core.h"
#include "ngosen-app-quirks.h"
#include "ngosen-log.h"
#include "ngosen-strings.h"

#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fcntl.h>
#include <iterator>

namespace ngosen {

    namespace {

        // The macros that `expands` accepts.
        template <typename Expands>
        uintptr_t newMacroTable(const std::vector<MacroEntry>& macros, Expands expands) {
            std::vector<char*>   definition;
            std::vector<uint8_t> keep;
            definition.reserve((macros.size() * 2) + 1);
            keep.reserve(macros.size());
            for (const auto& macro : macros) {
                // The C API takes char** but does not write through it.
                definition.push_back(const_cast<char*>(macro.key.data()));   //NOLINT
                definition.push_back(const_cast<char*>(macro.value.data())); //NOLINT
                keep.push_back(expands(macro) ? 1 : 0);
            }
            definition.push_back(nullptr);
            return NewMacroTableOf(definition.data(), keep.data());
        }

        std::vector<KeymapEntry> readList(const std::string& path, const char* name) {
            std::string text;
            return readFile(path, text) ? iniList(parseIni(text), name) : std::vector<KeymapEntry>{};
        }

        uintptr_t openDictionaryAt(const std::string& path) {
            const int fd = ::open(path.c_str(), O_RDONLY | O_CLOEXEC);
            return fd != -1 ? NewDictionary(static_cast<uintptr_t>(fd)) : 0;
        }

        // Words the user added in the fcitx5 edition, which keeps its data in the same folder.
        constexpr const char* OwnWordsName = "my-words";

        // Editors and atomic saves also leave temporary files there.
        bool isSettingsFile(GFile* file) {
            if (file == nullptr)
                return false;
            gchar*     name  = g_file_get_basename(file);
            const bool known = g_strcmp0(name, "ngosen.conf") == 0 || g_strcmp0(name, "ngosen-macro-table.conf") == 0 || g_strcmp0(name, "ngosen-custom-keymap.conf") == 0 ||
                g_strcmp0(name, "vietnamese.cm.dict") == 0 || g_strcmp0(name, OwnWordsName) == 0;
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
        DeleteObject(englishMacroTable_);
        DeleteObject(oneLineMacroTable_);
        DeleteObject(oneLineEnglishMacroTable_);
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
        loadOwnWords();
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
        // An engine keeps its own reference to the tables, so the old handles can go now.
        DeleteObject(macroTable_);
        DeleteObject(englishMacroTable_);
        DeleteObject(oneLineMacroTable_);
        DeleteObject(oneLineEnglishMacroTable_);
        DeleteObject(dictionary_);
        loadMacros();
        dictionary_ = openDictionary();
        loadWebTerminalApps(readWebTerminalApps(paths_.webTerminalAppsFile()));
        setEnglishPrograms(readEnglishPrograms(paths_.englishProgramsFile()));
    }

    void IBusResources::loadMacros() {
        std::string text;
        const auto  macros = readFile(paths_.macroFile(), text) ? iniMacros(parseIni(text)) : std::vector<MacroEntry>{};
        // A macro set for English expands there even for those who keep the others to Vietnamese.
        const bool both           = settings_.options.enableMacroInOffMode;
        const auto vietnamese     = [](const MacroEntry& macro) { return macro.scope != MacroScope::English; };
        const auto english        = [both](const MacroEntry& macro) { return macro.scope == MacroScope::English || (both && macro.scope == MacroScope::Both); };
        const auto oneLine        = [](const MacroEntry& macro) { return macro.value.find_first_of("\r\n") == std::string::npos; };
        macroTable_               = newMacroTable(macros, vietnamese);
        englishMacroTable_        = newMacroTable(macros, english);
        oneLineMacroTable_        = newMacroTable(macros, [&](const MacroEntry& macro) { return vietnamese(macro) && oneLine(macro); });
        oneLineEnglishMacroTable_ = newMacroTable(macros, [&](const MacroEntry& macro) { return english(macro) && oneLine(macro); });
        options_                  = settings_.options;
        if (std::any_of(macros.begin(), macros.end(), [](const MacroEntry& macro) { return macro.scope == MacroScope::English; }))
            options_.enableMacroInOffMode = true;
    }

    void IBusResources::switchProgram(const std::string& program, bool english) {
        auto programs = englishPrograms();
        if (english)
            programs.insert(program);
        else
            programs.erase(program);
        if (!writeEnglishPrograms(paths_.englishProgramsFile(), programs))
            NGOSEN_WARN("Cannot save the terminal programs kept in English");
        setEnglishPrograms(std::move(programs));
    }

    // Deleting the file makes Ngó Sen learn these apps again.
    void IBusResources::webTerminalAppsChanged() {
        if (!writeWebTerminalApps(paths_.webTerminalAppsFile(), webTerminalApps_))
            NGOSEN_WARN("Could not save the apps with an xterm.js terminal");
    }

    // The field is no longer in sight, so the notice comes from the desktop.
    void IBusResources::conversionInterrupted() {
        const std::string tip = _("The rest of the text was not converted, as the cursor left the field. Click where the converted text ends, then press the key again to add it.");
        NGOSEN_INFO("Convert key: " + tip);
        notify(_("Convert"), tip);
    }

    // The fcitx5 edition keeps its table there too, so a table the user put there serves both.
    void IBusResources::openDiacritics(bool evenIfOff) {
        std::error_code error;
        // With Đoán dấu off, other rules must still leave the words the user added.
        const bool guardsOwnWords = std::filesystem::exists(paths_.dataDir + "/" + OwnWordsName, error);
        if (diacritics_ != 0 || (!settings_.options.opensDiacritics() && !guardsOwnWords && !evenIfOff))
            return;
        // What the user typed is learned there; keep it from other users.
        g_mkdir_with_parents(paths_.dataDir.c_str(), 0700);
        std::string table = paths_.dataDir + "/diacritics.timsen";
        if (!std::filesystem::exists(table, error))
            table = bundledDiacriticsFile();
        diacriticsTable_          = table;
        const std::string extras  = extrasBesideTable();
        const std::string learned = paths_.dataDir + "/learned-diacritics";
        diacritics_               = DiacriticsOpen(table.c_str(), extras.c_str(), learned.c_str());
        if (diacritics_ == 0) {
            NGOSEN_WARN("Đoán dấu has no table: put one at " + paths_.dataDir + "/diacritics.timsen");
            return;
        }
        if (const std::string problem = takeText(DiacriticsProblem(diacritics_)); !problem.empty())
            NGOSEN_WARN("Đoán dấu could not read what it learned, so it learns nothing new: " + problem);
        loadOwnWords();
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
        }
    }

    // The settings window asks right after it saves a setting, which settings_ takes up only between words.
    void IBusResources::openSavedDiacritics() {
        if (diacritics_ == 0)
            openDiacritics(savedSettings().options.opensDiacritics());
    }

    void IBusResources::loadOwnWords() {
        if (diacritics_ == 0)
            return;
        if (const std::string error = takeText(DiacriticsLoadMine(diacritics_)); !error.empty())
            NGOSEN_WARN("Could not read your own words: " + error);
    }

    std::string IBusResources::extrasBesideTable() const {
        if (diacriticsTable_.empty())
            return "";
        // Only lists beside the table: a list made for another table can give marks it never had.
        return std::filesystem::path(diacriticsTable_).replace_filename("diacritics.names").string();
    }

    bool IBusResources::seesClicksIn(const Field& field) const {
        // GNOME Shell resets the field when its window is clicked or touched, before it passes on the next key.
        return keepsLastEditPerTurn(field) || (field.x11Window && x11PressesTold.load(std::memory_order_acquire));
    }

    uintptr_t IBusResources::shellDiacritics() {
        // Tried once, so a missing table is not read again at every selection.
        if (diacritics_ == 0 && !shellTableTried_) {
            shellTableTried_ = true;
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
        const size_t                split  = request.find('\n');
        const auto                  answer = answerAsk(request.substr(0, split), split == std::string::npos ? "" : request.substr(split + 1));
        const std::filesystem::path asked(path);
        const std::filesystem::path reply = asked.parent_path() / ("answer-" + asked.filename().string().substr(sizeof("ask-") - 1));
        const std::string           text  = answer.first + '\n' + answer.second;
        GError*                     write = nullptr;
        if (!g_file_set_contents_full(reply.c_str(), text.data(), static_cast<gssize>(text.size()), G_FILE_SET_CONTENTS_CONSISTENT, 0600, &write)) {
            NGOSEN_WARN(std::string("Cannot answer the settings window: ") + write->message);
            g_error_free(write);
        }
    }

    std::pair<std::string, std::string> IBusResources::answerAsk(const std::string& command, const std::string& argument) {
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
        } else if (command == "OpenApps") {
            answer = {"true", openApps()};
        } else if (command == "ChatShorthandList") {
            answer = {"true", chatShorthandList()};
        } else if (command == "ExpandShorthandAgain") {
            const auto [ok, why] = expandShorthandAgain(argument);
            answer               = {boolText(ok), why};
        } else if (command == "KeepShorthandAsTyped") {
            const auto [ok, why] = keepShorthandAsTyped(argument);
            answer               = {boolText(ok), why};
        } else {
            NGOSEN_WARN("Unknown request from the settings window: " + command);
        }
        return answer;
    }

    void IBusResources::noteApp(const std::string& app) {
        if (!recentApps_.empty() && recentApps_.front() == app)
            return;
        if (!canHaveOwnSettings(app))
            return;
        const auto known = std::find(recentApps_.begin(), recentApps_.end(), app);
        if (known == recentApps_.end())
            recentApps_.insert(recentApps_.begin(), app);
        else
            std::rotate(recentApps_.begin(), known, std::next(known));
    }

    std::string IBusResources::openApps() const {
        std::string list;
        for (const auto& app : recentApps_)
            list += (list.empty() ? "" : "\n") + app;
        return list;
    }

    void IBusResources::saveLearnedNow() {
        if (diacritics_ != 0)
            DiacriticsSave(diacritics_, 1);
    }

    std::pair<std::string, std::string> IBusResources::diacriticsStatus() const {
        if (diacritics_ == 0)
            return {settings_.options.opensDiacritics() ? "missing" : "off", ""};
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
        // The chat abbreviations kept as typed are the user's picks, not learned, so they stay.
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

    std::pair<bool, std::string> IBusResources::learnedNewWords() {
        openSavedDiacritics();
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
        openSavedDiacritics();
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
        // The first word added while Đoán dấu is off creates the file that opens it.
        openSavedDiacritics();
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

    std::pair<bool, std::string> IBusResources::keepShorthandAsTyped(const std::string& key) {
        const std::string error = takeText(ShorthandKeepAsTyped(chatShorthand_, key.c_str()));
        if (!error.empty()) {
            NGOSEN_WARN("Could not keep a chat abbreviation as typed: " + error);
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
