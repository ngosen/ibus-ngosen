/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "ngosen-engine-resources.h"
#include "ngosen-options.h"

#include <functional>
#include <map>
#include <string>
#include <vector>

namespace ngosen {

    // fcitx5's ini format and key names, so importing the fcitx5 edition's files is a copy.
    struct IBusSettings;

    struct IniFile {
        std::map<std::string, std::string>                        top;
        std::map<std::string, std::map<std::string, std::string>> sections;
    };

    IniFile parseIni(const std::string& text);
    // The spaces fcitx5 strips around a line.
    std::string              trimIni(const std::string& text);
    std::string              escapeIniValue(const std::string& value);

    std::vector<KeymapEntry> iniList(const IniFile& ini, const std::string& name);
    // The typing a macro expands in; a row without a scope has the first.
    enum class MacroScope {
        Both,
        Vietnamese,
        English
    };
    struct MacroEntry {
        std::string key;
        std::string value;
        MacroScope  scope = MacroScope::Both;
    };
    std::vector<MacroEntry> iniMacros(const IniFile& ini);
    // Limits to Vietnamese typing the macros with symbols saved while only that typing expanded them,
    // and marks the table so later ones keep the scope the user gives them. False when none was.
    bool limitSavedSymbolMacros(std::string& text, const IBusSettings& settings);
    // The values of [name], keyed 0, 1, …, as fcitx5 stores a key list.
    std::vector<std::string> iniKeyList(const IniFile& ini, const std::string& name);

    // The names the Vietnamese engine knows, for the settings window to offer.
    const std::vector<std::string>& inputMethodNames();
    const std::vector<std::string>& charsetNames();

    struct IBusSettings {
        Options options;
        bool    enableDictionary   = false;
        bool    enableCustomKeymap = false;
        // Straight into fields that can delete around the cursor, underlined elsewhere.
        bool directTyping = true;
        // Switches between English and Vietnamese; empty when the user turned the key off.
        std::vector<std::string> toggleKeys;
        // As in fcitx5, the toggle key switches every app unless the user picked each app on its own.
        bool toggleEachApp = false;
        // Opens the menu of typing modes; empty when the user turned it off.
        std::vector<std::string> modeMenuKeys;
        // Which per-app switches the menu lists; one the app in use has on is listed anyway. Hidden by
        // default, as in fcitx5.
        bool showModeVim      = false;
        bool showModeTeencode = false;
        bool showModeLatex    = false;
        // Menus and notices in English when "English"; Vietnamese otherwise, as in fcitx5.
        std::string uiLanguage = "Vietnamese";
        // Converts the selected text with the convert options; off by default, as in fcitx5.
        std::vector<std::string> convertKeys;
    };

    // The fcitx5 edition's defaults, without the features that delete text the app already has.
    IBusSettings defaultSettings();
    // Reads only the keys the IBus edition uses; a missing or unknown value keeps the default.
    IBusSettings readSettings(const IniFile& ini);
    // Writes every key readSettings() reads, so the settings window finds them all in the file.
    std::string settingsText(const IBusSettings& settings);
    // Sets one key and keeps the rest of the file as the user or the settings window wrote it.
    std::string withSetting(const std::string& text, const std::string& key, const std::string& value);
    // fcitx5 upgrades its file only when it runs, so one it left at an older SettingsVersion gets the
    // upgrades of fcitx5's upgradeSettings() for a saved file before it is imported.
    IniFile upgradedFcitxSettings(IniFile fcitx);

    struct SettingsPaths {
        std::string          configDir;      // ~/.config/ngosen
        std::string          dataDir;        // ~/.local/share/ngosen
        std::string          fcitxConfigDir; // ~/.config/fcitx5/conf
        std::string          fcitxDataDir;   // ~/.local/share/fcitx5/ngosen
        std::string          stateDir;       // ~/.local/state/ngosen

        static SettingsPaths fromEnvironment();
        std::string          settingsFile() const;
        std::string          macroFile() const;
        std::string          keymapFile() const;
        std::string          dictionaryFile() const;
        std::string          appModesFile() const;
        std::string          appSwitchesFile() const;
        std::string          inputMethodAppsFile() const;
        std::string          charsetAppsFile() const;
        std::string          vimAppsFile() const;
        std::string          teencodeAppsFile() const;
        std::string          latexAppsFile() const;
        std::string          englishProgramsFile() const;
        std::string          webTerminalAppsFile() const;
        // Marks the import as done, so deleting ngosen.conf brings back the defaults.
        std::string importedMark() const;
        // Marks Sen as switched on once, so turning it off afterwards sticks.
        std::string senDefaultMark() const;
        // There while typing English. Not a setting: deleting ngosen.conf does not switch back.
        std::string englishMark() const;
        // Marks the forward-keys extension as enabled once, so turning it off is not undone.
        std::string extensionEnabledMark() const;
        // Marks the duplicate English (US) source as handled once, so a source added back stays.
        std::string duplicateLayoutMark() const;
        // Mark the notices told once: that Đoán dấu learns, and the first chat abbreviation expanded.
        std::string learningAnnouncedMark() const;
        std::string shorthandAnnouncedMark() const;
    };

    bool readFile(const std::string& path, std::string& content);
    // Through a temporary file in the same directory, so a reader never sees half a file.
    bool writeFileAtomically(const std::string& path, const std::string& content);

    using FileWriter = std::function<bool(const std::string& path, const std::string& content)>;

    bool readEnglishOn(const SettingsPaths& paths);
    bool saveEnglishOn(const SettingsPaths& paths, bool on);

    // On the first run, copies the fcitx5 edition's settings, or writes the defaults when it has none.
    // Never overwrites a file. The import is marked done last, so a run stopped halfway is finished
    // by the next one. Returns false when a write failed.
    bool prepareSettings(const SettingsPaths& paths, const FileWriter& write = writeFileAtomically);

    // "1.2.1-1" reads as "1.2": a bug-fix release shares its feature release's notice.
    std::string featureRelease(const std::string& version);
    // The feature release to tell an updated user about, recorded in the settings file so it is told
    // once; empty when the file already names it or a later one. Kept out of IBusSettings, so a backup
    // from the fcitx5 edition, which counts its releases its own way, does not carry it over.
    std::string releaseToAnnounce(const SettingsPaths& paths, const std::string& version, const FileWriter& write = writeFileAtomically);

} // namespace ngosen
