/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "ngosen-engine-resources.h"
#include "ngosen-ibus-config.h"

#include <gio/gio.h>

#include <functional>

namespace ngosen {

    // The word list that comes with the package.
    std::string bundledDictionaryFile();
    std::string bundledEnglishWordsFile();
    std::string bundledKeepWordsFile();
    std::string bundledDiacriticsFile();
    std::string bundledChatShorthandFile();

    // Settings and tables every field shares.
    class IBusResources final : public EngineResources {
      public:
        explicit IBusResources(SettingsPaths paths);
        ~IBusResources() override;
        IBusResources(const IBusResources&)            = delete;
        IBusResources& operator=(const IBusResources&) = delete;

        const Options& options() const override {
            return options_;
        }
        std::vector<KeymapEntry> customKeymap() const override {
            return settings_.enableCustomKeymap ? keymap_ : std::vector<KeymapEntry>{};
        }
        uintptr_t dictionary() const override {
            return dictionary_;
        }
        uintptr_t macroTable() const override {
            return macroTable_;
        }
        uintptr_t englishMacroTable() const override {
            return englishMacroTable_;
        }
        uintptr_t oneLineMacroTable(bool english) const override {
            return english ? oneLineEnglishMacroTable_ : oneLineMacroTable_;
        }
        uintptr_t englishWords() const override {
            return englishWords_;
        }
        uintptr_t keepWords() const override {
            return keepWords_;
        }
        uintptr_t chatShorthand() const override {
            return chatShorthand_;
        }
        uintptr_t diacritics() const override {
            return settings_.options.opensDiacritics() ? diacritics_ : 0;
        }
        uintptr_t ownWords() const override {
            return diacritics_;
        }
        uintptr_t shellDiacritics() override;
        bool      seesClicksIn(const Field& field) const override;
        Recorder& recorder() override {
            return recorder_;
        }

        const IBusSettings& settings() const {
            return settings_;
        }
        const SettingsPaths& paths() const {
            return paths_;
        }
        // Writes one setting and returns what the file now says. The file monitor reloads it
        // between words, as for a change the settings window makes.
        bool saveSetting(const std::string& key, const std::string& value, IBusSettings& saved) const;
        // What the file says now, which settings() catches up with only between words.
        IBusSettings savedSettings() const;

        // Counts reloads, so a field knows its engine was built from older settings.
        unsigned generation() const {
            return generation_;
        }
        // Called between words only, as a field's engine is rebuilt after it.
        void reloadIfChanged();
        void noticeChange();
        // The English marker changed under the engine, which reads it again between words.
        void noticeEnglishChange();
        bool takeEnglishChange();
        void onChange(std::function<void()> callback) {
            onChange_ = std::move(callback);
        }
        // ibus-ngosen-toggle left its request; the engine switches as with the toggle key.
        void noticeToggleRequest(const std::string& path);
        void onToggleRequest(std::function<void(const std::string&)> callback) {
            onToggleRequest_ = std::move(callback);
        }
        // ibus-ngosen-save-log left its request; the engine saves the typing log and answers.
        void noticeSaveLogRequest(const std::string& path);
        void onSaveLogRequest(std::function<void(const std::string&)> callback) {
            onSaveLogRequest_ = std::move(callback);
        }

        // The settings window left a question about Đoán dấu or the chat abbreviations; answers it.
        void noticeAsk(const std::string& path);
        // The status and the text that answer one question; "unknown" for one this engine does not know.
        std::pair<std::string, std::string> answerAsk(const std::string& command, const std::string& argument);

        // Keeps a terminal program in English, or gives it Vietnamese again, and saves that.
        void switchProgram(const std::string& program, bool english);

        // An app typed or clicked in, for the settings window to offer. Kept in memory only.
        void noteApp(const std::string& app);

        // Writes what Đoán dấu learned and waits for the disk, for the engine about to exit.
        void saveLearnedNow();
        // For the settings window. Đoán dấu's table is "off" (never opened), "loaded" or "missing", with
        // why the file of what it learned did not load, if it did not.
        std::pair<std::string, std::string> diacriticsStatus() const;
        // Saves what Đoán dấu learned: "saved", "unchanged" or "failed", with why it failed.
        std::pair<std::string, std::string> saveLearned();
        // Forgets what Đoán dấu learned and the abbreviations kept as typed, in memory and on disk.
        std::pair<bool, std::string> forgetLearned();
        // The corrections learned from words typed over, one per line: typed, a tab, the word it becomes.
        // False when Đoán dấu is not open.
        std::pair<bool, std::string>        learnedCorrections() const;
        std::pair<std::string, std::string> dropCorrection(const std::string& typed);
        // The learned words the table lacks or barely holds, one per line: the word, a tab, how often it was
        // learned. False when Đoán dấu is not open.
        std::pair<bool, std::string> learnedNewWords();
        // Forgets one learned word and every phrase holding it: "forgotten", "closed" or "failed" with why.
        std::pair<std::string, std::string> forgetLearnedWord(const std::string& word);
        // Takes in a saved dictionary of what was learned: "imported", "closed" or "failed" with why.
        std::pair<std::string, std::string> importLearned(const std::string& text);
        // Reads the user's own words again: "loaded", "closed" or "failed" with why.
        std::pair<std::string, std::string> reloadMyWords();
        // The chat abbreviations, one per line: key, text and "kept" when kept as typed, tab separated.
        std::string                  chatShorthandList() const;
        std::pair<bool, std::string> expandShorthandAgain(const std::string& key);
        std::pair<bool, std::string> keepShorthandAsTyped(const std::string& key);
        // The first abbreviation expanded since awaitShorthandUse(), as "key<tab>text"; empty while none was.
        void        awaitShorthandUse();
        std::string takeFirstShorthandUse();

      private:
        void          webTerminalAppsChanged() override;
        void          conversionInterrupted() override;
        void          load();
        void          loadMacros();
        uintptr_t     openDictionary() const;
        void          openDiacritics(bool evenIfOff);
        void          openSavedDiacritics();
        void          applyDiacriticsOptions();
        void          loadOwnWords();
        std::string   extrasBesideTable() const;
        std::string   openApps() const;

        SettingsPaths paths_;
        IBusSettings  settings_;
        // The saved options, with macros allowed in English typing once one is set for it.
        Options                                 options_;
        std::vector<KeymapEntry>                keymap_;
        std::vector<std::string>                recentApps_; // latest first
        uintptr_t                               dictionary_               = 0;
        uintptr_t                               macroTable_               = 0;
        uintptr_t                               englishMacroTable_        = 0;
        uintptr_t                               oneLineMacroTable_        = 0;
        uintptr_t                               oneLineEnglishMacroTable_ = 0;
        uintptr_t                               englishWords_             = 0;
        uintptr_t                               keepWords_                = 0;
        uintptr_t                               chatShorthand_            = 0;
        uintptr_t                               diacritics_               = 0;
        std::string                             diacriticsTable_;
        bool                                    shellTableTried_ = false;
        guint                                   saveTimer_       = 0;
        unsigned                                generation_      = 0;
        bool                                    changed_         = false;
        bool                                    englishChanged_  = false;
        GFileMonitor*                           monitor_         = nullptr;
        GFileMonitor*                           dataMonitor_     = nullptr;
        GFileMonitor*                           stateMonitor_    = nullptr;
        Recorder                                recorder_;
        std::function<void()>                   onChange_;
        std::function<void(const std::string&)> onToggleRequest_;
        std::function<void(const std::string&)> onSaveLogRequest_;
    };

} // namespace ngosen
