/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "bamboo-core.h"
#include "ngosen-ibus-config.h"
#include "ngosen-ibus-keys.h"
#include "ngosen-ibus-menu.h"
#include "ngosen-ibus-mode-menu.h"
#include "ngosen-ibus-sources.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string>

namespace fs = std::filesystem;
using namespace ngosen;

namespace {

    int  failures = 0;

    void check(bool ok, const std::string& what) {
        if (!ok) {
            ++failures;
            std::cout << "FAIL " << what << '\n';
        }
    }

    std::string read(const std::string& path) {
        std::string text;
        return readFile(path, text) ? text : "<missing>";
    }

    void write(const std::string& path, const std::string& text) {
        fs::create_directories(fs::path(path).parent_path());
        check(writeFileAtomically(path, text), "write " + path);
    }

    std::string valueOf(const IniFile& ini, const char* key) {
        const auto it = ini.top.find(key);
        return it == ini.top.end() ? "<missing>" : it->second;
    }
    bool sameOptions(const IBusSettings& a, const IBusSettings& b) {
        return settingsText(a) == settingsText(b);
    }

    SettingsPaths pathsIn(const fs::path& root) {
        return {root / "config/ngosen", root / "data/ngosen", root / "config/fcitx5/conf", root / "data/fcitx5/ngosen"};
    }

    // As the fcitx5 edition writes them: defaults are commented out.
    const char* const FcitxSettings = "# Mode\n# Mode=Sen\nMode=Preedit\nInputMethod=VNI\nSettingsVersion=3\n"
                                      "DoubleSpaceToPeriod=True\nVietnameseOn=True\n# W2U=Non-Start\nW2U=Everywhere\nRetoneSelection=False\n"
                                      "RetypeAfterSwitch=True\nDoubleHyphenToEmDash=True\nEnableMacroInOffMode=True\nToggleScope=Each app\n";
    const char* const FcitxMacros   = "[Macro]\n[Macro/0]\nKey=ko\nValue=không\n[Macro/1]\nKey=vn\nValue=\"Việt Nam\"\n";

    void              testValues() {
        for (const std::string value : {"không", "a b", "x\"y", "back\\slash", "line\nbreak", "", "  lead", "tab\tin", "100%"}) {
            const IniFile ini = parseIni("Key=" + escapeIniValue(value) + "\n");
            const auto    it  = ini.top.find("Key");
            check(it != ini.top.end() && it->second == value, "value round trip: " + value);
        }
        check(parseIni("Key=\"a\\qb\"\n").top.count("Key") == 0, "an unknown escape drops the value, as in fcitx5");
        check(parseIni("Key=a\\nb\n").top.at("Key") == "a\\nb", "an unquoted value has no escapes, as in fcitx5");
        check(parseIni("Key=  spaced  \n").top.at("Key") == "  spaced", "spaces at the ends of a line are dropped");
    }

    void testEmojiWords() {
        const auto edits = emojiWordEdits(parseIni("[Words]\n[Words/0]\nKeyword=mèo\nEmoji=🐱\nOn=False\n[Words/1]\nKeyword=cơm\nEmoji=🍜\n"
                                                   "[Words/2]\nKeyword=\nEmoji=🍚\n[Words/4]\nKeyword=xa\nEmoji=🚗\n"));
        check(edits.size() == 2, "emoji words stop at the first missing index and skip an empty keyword");
        check(edits.size() == 2 && edits[0].keyword == "mèo" && edits[0].emoji == "🐱" && !edits[0].on, "an emoji word turned off");
        check(edits.size() == 2 && edits[1].keyword == "cơm" && edits[1].on, "On defaults to true, as in fcitx5");
    }

    void testLists() {
        const auto macros = iniList(parseIni(FcitxMacros), "Macro");
        check(macros.size() == 2 && macros[0].key == "ko" && macros[0].value == "không" && macros[1].value == "Việt Nam", "macro list");
        const auto gap = iniList(parseIni("[Macro/0]\nKey=a\nValue=b\n[Macro/2]\nKey=c\nValue=d\n"), "Macro");
        check(gap.size() == 1, "a list stops at the first missing index, as in fcitx5");
    }

    void testSettings() {
        const IBusSettings defaults = defaultSettings();
        check(sameOptions(readSettings(parseIni("")), defaults), "an empty file reads as the defaults");
        IBusSettings expected = defaults;
        expected.options      = defaultOptions;
        // fcitx5's own setting defaults to the end of a sentence; the core's is for tests.
        expected.options.emojiAtSentenceEnd = true;
        // A new install starts without the built-in emoji keywords, as in fcitx5.
        expected.options.emojiBuiltinWords = false;
        check(sameOptions(defaults, expected), "the defaults are the fcitx5 edition's");
        check(defaults.options.retypeAfterSwitch, "Cứu chữ is on by default, as in fcitx5");
        check(defaults.options.retoneSelection, "RetoneSelection is on by default, as in fcitx5");
        check(defaults.options.rawWordAfterSlash, "RawWordAfterSlash is on by default, as in fcitx5");

        const IBusSettings read = readSettings(parseIni(FcitxSettings));
        check(read.options.inputMethod == "VNI", "InputMethod is read");
        check(read.options.w2u == 2, "W2U is read by name");
        check(read.options.doubleSpaceToPeriod && read.options.doubleHyphenToEmDash, "the punctuation options are read");
        check(!defaults.options.enableMacroInOffMode, "macros in English are off by default");
        check(read.options.enableMacroInOffMode, "EnableMacroInOffMode is read");
        check(read.options.retypeAfterSwitch, "RetypeAfterSwitch is read");
        check(!read.options.retoneSelection, "RetoneSelection is read");

        const IBusSettings odd = readSettings(parseIni("InputMethod=Nope\nModernStyle=yes\nOutputCharset=Nope\nLockWordModifier=Disabled\n"));
        check(odd.options.inputMethod == "Telex" && odd.options.modernStyle && odd.options.outputCharset == "Unicode", "unknown values keep the defaults");
        check(odd.options.lockWordKey == LockWordKey::None, "LockWordModifier is read by name");

        IBusSettings changed                 = defaults;
        changed.options.inputMethod          = "VNI";
        changed.options.outputCharset        = "TCVN3 (ABC)";
        changed.options.bracketTransform     = 1;
        changed.options.lockWordKey          = LockWordKey::Alt;
        changed.options.timeFormat           = "%H giờ %M";
        changed.options.modernStyle          = false;
        changed.options.retoneSelection      = false;
        changed.options.rawWordAfterSlash    = false;
        changed.options.retypeAfterSwitch    = false;
        changed.options.doubleSpaceToPeriod  = true;
        changed.options.doubleHyphenToEmDash = true;
        changed.options.enableMacroInOffMode = true;
        changed.enableDictionary             = true;
        changed.enableCustomKeymap           = true;
        changed.directTyping                 = true;
        changed.options.emojiSuggestions     = false;
        changed.options.yahooEmoticons       = false;
        changed.options.emojiReplacesWord    = true;
        changed.options.englishEmojiKeywords = false;
        changed.options.emojiAtSentenceEnd   = false;
        changed.shortcutEmoji                = "m";
        changed.showModeEmoji                = false;
        const std::string text               = settingsText(changed);
        check(sameOptions(readSettings(parseIni(text)), changed), "settings round trip");
        check(!readSettings(parseIni(text)).options.retoneSelection, "RetoneSelection round trip");
        check(!readSettings(parseIni(text)).options.rawWordAfterSlash, "RawWordAfterSlash round trip");
        check(!readSettings(parseIni(text)).options.retypeAfterSwitch, "RetypeAfterSwitch round trip");
        check(readSettings(parseIni(text)).options.enableMacroInOffMode, "EnableMacroInOffMode round trip");
        check(parseIni(text).top.at("EmojiPlacement") == "Instead of the word", "EmojiPlacement is written by fcitx5's label");
        check(readSettings(parseIni(text)).options.emojiReplacesWord && !readSettings(parseIni(text)).options.emojiSuggestions, "emoji options round trip");
        check(!readSettings(parseIni(text)).options.englishEmojiKeywords, "EnglishEmojiKeywords round trip");
        check(parseIni(text).top.at("EmojiOfferAt") == "After each word" && !readSettings(parseIni(text)).options.emojiAtSentenceEnd, "EmojiOfferAt round trip by fcitx5's label");
        check(parseIni(text).top.size() == 71, "the file has every key");
        {
            IBusSettings guessing                     = defaultSettings();
            guessing.options.guessDiacritics          = false;
            guessing.options.guessInTerminals         = true;
            guessing.options.guessSayings             = true;
            guessing.options.learnDiacritics          = false;
            guessing.options.phraseWords              = 0;
            guessing.options.chatShorthand            = false;
            guessing.options.chatShorthandInTerminals = true;
            guessing.shortcutSuggest                  = "h";
            guessing.showModeSuggest                  = false;
            const std::string  written                = settingsText(guessing);
            const IniFile      ini                    = parseIni(written);
            const IBusSettings read                   = readSettings(ini);
            check(ini.top.at("PhraseSuggestions") == "False", "phrase suggestions are a switch, as in fcitx5");
            check(!read.options.guessDiacritics && read.options.guessInTerminals && read.options.guessSayings && !read.options.learnDiacritics && read.options.phraseWords == 0,
                  "Đoán dấu's settings round trip");
            check(!read.options.chatShorthand && read.options.chatShorthandInTerminals, "chat abbreviation settings round trip");
            check(read.shortcutSuggest == "h" && !read.showModeSuggest, "the suggestions item's settings round trip");
            for (const char* removed : {"GuessFixStrength", "WideFixing", "KeepAfter", "WordPhrases", "EmojiPickKeys", "EmojiShown", "CapitalizeStartOfText", "DdFreeStyle"})
                check(ini.top.count(removed) == 0, std::string(removed) + " is no longer a setting, as in fcitx5");
            // A phrase length saved before the switch existed sets it; a saved switch wins.
            check(readSettings(parseIni("WordPhrases=Off\n")).options.phraseWords == 0, "a saved Off length keeps phrases off");
            check(readSettings(parseIni("WordPhrases=3 words (experimental)\n")).options.phraseWords == 2, "a saved 3-word length gives the two-word phrases");
            check(readSettings(parseIni("WordPhrases=Off\nPhraseSuggestions=True\n")).options.phraseWords == 2, "the switch wins over an old length");
            const IBusSettings fresh = defaultSettings();
            check(!fresh.options.guessDiacritics && fresh.options.fixTypos && fresh.options.learnDiacritics && fresh.options.chatShorthand && fresh.options.phraseWords == 2,
                  "fixing, learning, phrases and chat abbreviations are on by default, Đoán dấu off, as in the fcitx5 edition");
            // Choices fcitx5 took away keep the core's fixed values, whatever an old file says.
            const IBusSettings old =
                readSettings(parseIni("GuessFixStrength=Cautious\nWideFixing=False\nKeepAfter=Once\nEmojiShown=2\nEmojiPickKeys=Tab the first\nDdFreeStyle=False\n"));
            check(old.options.guessFixStrength == 2 && old.options.wideFixing && old.options.keepAfter == 1 && old.options.emojiShown == 5 &&
                      old.options.emojiPickKeys == EmojiPickKeys::SemicolonThenTab && old.options.ddFreeStyle,
                  "removed choices take the fixed values, as in fcitx5");
            check(readSettings(parseIni("AutoCapitalizeAfterPunctuation=True\n")).options.capitalizeStartOfText &&
                      !readSettings(parseIni("AutoCapitalizeAfterPunctuation=False\nCapitalizeStartOfText=True\n")).options.capitalizeStartOfText,
                  "capitalizing the start of the text follows Auto Capitalize");
        }
        {
            IBusSettings changed              = defaultSettings();
            changed.options.fixTypos          = false;
            changed.options.emojiBuiltinWords = true;
            const IniFile      ini            = parseIni(settingsText(changed));
            const IBusSettings read           = readSettings(ini);
            check(valueOf(ini, "FixTypos") == "False" && valueOf(ini, "EmojiBuiltinWords") == "True", "the new settings are written by fcitx5's labels");
            check(!read.options.fixTypos && read.options.emojiBuiltinWords, "the new settings round trip");
        }
        check(parseIni(text).top.count("SpellCheck") == 0 && parseIni(text).top.count("ShowMenuSpellCheck") == 0, "Spell Check is not a setting");
        // fcitx5 reads SettingsVersion as the version of its own upgrades.
        check(parseIni(text).top.count("SettingsVersion") == 0, "no SettingsVersion");
    }

    void testOneSetting() {
        const std::string mine = "# my note\nInputMethod=Telex\nModernStyle=True\n";
        check(withSetting(mine, "ModernStyle", "False") == "# my note\nInputMethod=Telex\nModernStyle=False\n", "one key changes, the rest stays");
        check(withSetting(mine, "EnableMacro", "True") == mine + "EnableMacro=True\n", "a missing key is added");
        check(withSetting("#ModernStyle=True\n", "ModernStyle", "False") == "#ModernStyle=True\nModernStyle=False\n", "a commented key is left alone");
        check(readSettings(parseIni(withSetting("ModernStyle=True\nModernStyle=True\n", "ModernStyle", "False"))).options.modernStyle == false, "every copy of the key changes");
        check(withSetting("A=1\n[Macro/0]\nKey=x\n", "ModernStyle", "False") == "A=1\nModernStyle=False\n[Macro/0]\nKey=x\n", "a new key goes before the first section");
        check(withSetting("[S]\nModernStyle=True\n", "ModernStyle", "False") == "ModernStyle=False\n[S]\nModernStyle=True\n", "a key inside a section is not the setting");
        check(parseIni(withSetting("", "OutputCharset", "TCVN3 (ABC)")).top.at("OutputCharset") == "TCVN3 (ABC)", "a value with spaces is quoted");
    }

    void testToggleKeys() {
        check(readSettings(parseIni("")).toggleKeys == defaultToggleKeys(), "no toggle key reads as Ctrl+Shift");
        check(readSettings(parseIni("ToggleKey=\n")).toggleKeys.empty(), "an empty toggle key turns the key off");
        check(readSettings(parseIni("ToggleKey=Alt+z Control+space\n")).toggleKeys == std::vector<std::string>{"Alt+z", "Control+space"}, "toggle keys are read");
        // fcitx5 allows these; here a bare Shift would switch on every capital.
        check(readSettings(parseIni("ToggleKey=Shift_L Zenkaku_Hankaku\n")).toggleKeys == defaultToggleKeys(), "single keys fall back to the default");
        check(readSettings(parseIni("ToggleKey=Shift_L Alt+z Nope+x\n")).toggleKeys == std::vector<std::string>{"Alt+z"}, "single and unknown keys are dropped");
        const std::vector<std::string> shiftAlt{"Shift+Alt_L", "Shift+Alt_R", "Alt+Shift_L", "Alt+Shift_R"};
        check(readSettings(parseIni("ToggleKey=Shift+Alt_L Shift+Alt_R Alt+Shift_L Alt+Shift_R\n")).toggleKeys == shiftAlt, "the Shift+Alt choice is read whole");

        IBusSettings changed = defaultSettings();
        changed.toggleKeys   = {"Alt+z", "Control+space"};
        check(readSettings(parseIni(settingsText(changed))).toggleKeys == changed.toggleKeys, "toggle keys round trip");
        changed.toggleKeys = {};
        check(readSettings(parseIni(settingsText(changed))).toggleKeys.empty(), "a key turned off stays off");
        check(parseIni(settingsText(defaultSettings()) + "ModernStyle=False\n").top.at("ModernStyle") == "False", "a key appended to the file is still a setting");

        const char* const fcitxKeys = "[ToggleKey]\n0=Alt+z\n2=Control+space\n";
        check(readSettings(parseIni(std::string(FcitxSettings) + fcitxKeys)).toggleKeys == std::vector<std::string>{"Alt+z"},
              "the fcitx5 edition's key list is imported, up to its first missing index");
        check(readSettings(parseIni(std::string(FcitxSettings) + "[ToggleKey]\n")).toggleKeys.empty(), "a key turned off in the fcitx5 edition stays off");
        check(readSettings(parseIni(std::string(FcitxSettings) + "[ToggleKey]\n0=\n")).toggleKeys.empty(), "an empty fcitx5 key entry turns the key off");
    }

    void testModeMenuSettings() {
        const IBusSettings defaults = readSettings(parseIni(""));
        check(defaults.modeMenuKeys == std::vector<std::string>{"grave"}, "the mode menu opens with ` by default, as in fcitx5");
        check(defaults.shortcutSen == "1" && defaults.shortcutPreedit == "q" && defaults.shortcutOff == "e", "menu shortcuts default to fcitx5's");
        check(readSettings(parseIni("ModeMenuKey=Shift+asciitilde\n")).modeMenuKeys == std::vector<std::string>{"Shift+asciitilde"}, "Shift+~ opens the menu");
        check(readSettings(parseIni("ModeMenuKey=\n")).modeMenuKeys.empty(), "an empty menu key turns the menu off");
        check(readSettings(parseIni("ModeMenuKey=Shift_L Nope\n")).modeMenuKeys == std::vector<std::string>{"grave"}, "a lone modifier falls back to `");
        check(readSettings(parseIni(std::string(FcitxSettings) + "[ModeMenuKey]\n0=apostrophe\n")).modeMenuKeys == std::vector<std::string>{"apostrophe"},
              "the fcitx5 edition's menu key list is imported");
        const IBusSettings shortcuts = readSettings(parseIni("ShortcutSen=a\nShortcutPreedit=semicolon\nShortcutOff=\n"));
        check(shortcuts.shortcutSen == "a" && shortcuts.shortcutPreedit == "q" && shortcuts.shortcutOff == "e", "a shortcut is one letter or digit");
        check(readSettings(parseIni("ShortcutOff=X\n")).shortcutOff == "x", "a shortcut written in capitals is read in lowercase");
        IBusSettings changed     = defaults;
        changed.modeMenuKeys     = {};
        changed.shortcutOff      = "x";
        changed.shortcutVim      = "m";
        changed.showModeVim      = false;
        changed.toggleEachApp    = true;
        changed.shortcutTeencode = "k";
        changed.showModeTeencode = false;
        changed.shortcutLatex    = "";
        changed.showModeLatex    = false;
        const IBusSettings rt    = readSettings(parseIni(settingsText(changed)));
        check(rt.modeMenuKeys.empty() && rt.shortcutOff == "x", "menu settings round trip");
        check(rt.shortcutVim == "m" && !rt.showModeVim, "the Vim item's settings round trip");
        check(rt.shortcutTeencode == "k" && !rt.showModeTeencode, "the teencode item's settings round trip");
        check(rt.shortcutLatex.empty() && !rt.showModeLatex, "the LaTeX item's settings round trip, an empty key as no key");
        check(defaults.shortcutLatex == "l" && defaults.showModeLatex, "LaTeX symbols are in the menu on l by default, as in fcitx5");
        check(!defaults.options.autoCapitalizeAfterPunctuation && !defaults.options.capitalizeStartOfText, "a new install does not capitalize, as in fcitx5");
        check(rt.toggleEachApp && parseIni(settingsText(changed)).top.at("ToggleScope") == "Each app", "ToggleScope round trip by fcitx5's label");
        check(!defaultSettings().toggleEachApp, "the toggle key switches every app by default, as in fcitx5");
        check(defaults.shortcutVim == "v" && defaults.showModeVim, "Vim mode is in the menu on v by default, as in fcitx5");
        const IBusSettings old = readSettings(parseIni("ShortcutDefault=r\nShowModeDefault=False\nModeOrder=Sen,Preedit,Emoji,Off,Default\n"));
        check(old.modeOrder == "Sen,Preedit,Off,Emoji,Suggest,Teencode,Vim,Latex" && old.showModeSen && old.shortcutSen == "1", "a config saved with Default Typing still reads");
        check(settingsText(old).find("Default") == std::string::npos, "and is saved without it");
    }

    std::vector<MenuMode> menuModes(const IBusSettings& settings) {
        std::vector<MenuMode> modes;
        for (const auto& item : modeMenuItems(settings))
            modes.push_back(item.mode);
        return modes;
    }

    std::string labelOf(const std::vector<MenuItem>& items, MenuMode mode) {
        for (const auto& item : items) {
            if (item.mode == mode)
                return item.label;
        }
        return {};
    }

    bool hasMode(const IBusSettings& settings, MenuMode mode) {
        const auto modes = menuModes(settings);
        return std::find(modes.begin(), modes.end(), mode) != modes.end();
    }

    void testModeMenuOrder() {
        using M                              = MenuMode;
        IBusSettings                settings = defaultSettings();
        const std::vector<MenuMode> all{M::Sen, M::Preedit, M::Off, M::Emoji, M::Suggest, M::Teencode, M::Vim, M::Latex};
        check(menuModes(settings) == all, "the typing modes come first, then the switches for an app, as in fcitx5");
        settings.options.fixTypos = false;
        check(menuModes(settings) == all, "learning alone keeps word suggestions in the menu");
        settings.options.learnDiacritics = false;
        check(!hasMode(settings, M::Suggest), "with Đoán dấu, fixing typos and learning all off, word suggestions are not in the menu");
        settings.options.learnDiacritics = true;
        settings.options.fixTypos        = true;
        settings.modeOrder               = "Off,Default,Sen,Emoji,Nope";
        check(menuModes(settings) == std::vector<MenuMode>{M::Off, M::Sen, M::Preedit, M::Emoji, M::Suggest, M::Teencode, M::Vim, M::Latex},
              "ModeOrder sorts each group, the modes it leaves out come last in their group");
        settings.modeOrder = "Vim,Teencode,Off,Latex,Sen";
        check(menuModes(settings) == std::vector<MenuMode>{M::Off, M::Sen, M::Preedit, M::Vim, M::Teencode, M::Latex, M::Emoji, M::Suggest},
              "a switch saved among the typing modes stays in its own group, in its saved order");
        check(groupedModeOrder("Sen,Preedit,Emoji,Suggest,Teencode,Off,Vim") == "Sen,Preedit,Off,Emoji,Suggest,Teencode,Vim,Latex",
              "the order saved before puts Off with the typing modes and adds LaTeX last");
        settings.modeOrder       = "Sen,Preedit,Emoji,Off";
        settings.showModePreedit = false;
        check(menuModes(settings) == std::vector<MenuMode>{M::Sen, M::Off, M::Emoji, M::Suggest, M::Teencode, M::Vim, M::Latex}, "a hidden mode is left out");
        check(menuKey(settings, IBUS_KEY_q, 0).kind == MenuKey::Pass, "the key of a hidden mode closes the menu and types");
        check(menuKey(settings, IBUS_KEY_d, 0).kind == MenuKey::Pass, "a key no item takes closes the menu and types");
        settings.showModePreedit = true;
        settings.modeOrder       = "Off,Sen";
        check(cycleMenuModes(settings) == std::vector<MenuMode>{M::Off, M::Sen}, "the cycle key skips the modes ModeOrder leaves out");
        for (const char* order : {"Vim,Off,Sen", "Emoji,Off,Sen", "Teencode,Off,Sen", "Suggest,Off,Sen", "Latex,Off,Sen"}) {
            settings.modeOrder = order;
            check(cycleMenuModes(settings) == std::vector<MenuMode>{M::Off, M::Sen}, std::string("the cycle key never flips a switch: ") + order);
        }
        check(labelOf(modeMenuItems(settings, {false, true, true}), M::Teencode) == "Teencode: on" && labelOf(modeMenuItems(settings, {}), M::Teencode) == "Teencode: off",
              "the teencode item says whether the app keeps teencode");
        check(menuKey(settings, IBUS_KEY_t, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_t, 0).mode == M::Teencode, "t picks the teencode item, as in fcitx5");
        settings.options.autoNonVnRestore = false;
        check(!hasMode(settings, M::Teencode), "teencode needs words to go back to their keys, so it leaves the menu without it");
        settings.options.autoNonVnRestore = true;
        check(labelOf(modeMenuItems(settings, {false, false, false, true}), M::Suggest) == "Word suggestions: on" &&
                  labelOf(modeMenuItems(settings, {}), M::Suggest) == "Word suggestions: off",
              "the suggestions item says whether the app has word suggestions");
        check(menuKey(settings, IBUS_KEY_g, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_g, 0).mode == M::Suggest, "g picks the suggestions item, as in fcitx5");
        settings.options.guessDiacritics = false;
        check(hasMode(settings, M::Suggest), "fixing typos keeps the item with Đoán dấu off");
        settings.options.fixTypos        = false;
        settings.options.learnDiacritics = false;
        check(!hasMode(settings, M::Suggest), "the words come from the word table, so the item leaves the menu without it");
        settings.options.learnDiacritics = true;
        settings.options.fixTypos        = true;
        check(labelOf(modeMenuItems(settings, {false, true}), M::Emoji) == "Emoji suggestions: on" &&
                  labelOf(modeMenuItems(settings, {false, false}), M::Emoji) == "Emoji suggestions: off",
              "the emoji item says whether the app has emoji suggestions");
        check(menuKey(settings, IBUS_KEY_w, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_w, 0).mode == M::Emoji, "w picks the emoji item, as in fcitx5");
        settings.options.emojiSuggestions = false;
        check(!hasMode(settings, M::Emoji), "with emoji suggestions off in the settings, the menu has no emoji item");
        settings.options.emojiSuggestions = true;
        check(labelOf(modeMenuItems(settings, {false}), M::Vim) == "Vim mode: off" && labelOf(modeMenuItems(settings, {true}), M::Vim) == "Vim mode: on",
              "the Vim item says whether the app has Vim mode");
        check(labelOf(modeMenuItems(settings, {}), M::Latex) == "LaTeX symbols: off" &&
                  labelOf(modeMenuItems(settings, {false, false, false, false, true}), M::Latex) == "LaTeX symbols: on",
              "the LaTeX item says whether the app turns commands into symbols");
        check(menuKey(settings, IBUS_KEY_l, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_l, 0).mode == M::Latex, "l picks the LaTeX item, as in fcitx5");
        settings.showModeLatex = false;
        check(!hasMode(settings, M::Latex) && menuKey(settings, IBUS_KEY_l, 0).kind == MenuKey::Pass, "the LaTeX item can be hidden");
        settings.showModeLatex = true;
        settings.modeOrder     = "Sen,Preedit,Off";
        settings.shortcutOff   = settings.shortcutSen;
        IBusLookupTable* table = newModeMenuTable(modeMenuItems(settings), 0);
        check(std::string(ibus_text_get_text(ibus_lookup_table_get_label(table, 2))).empty(), "an item whose key an earlier one took shows no key");
        g_object_unref(g_object_ref_sink(table));
        settings.shortcutOff = defaultSettings().shortcutOff;
        settings.showModeSen = settings.showModePreedit = settings.showModeOff = settings.showModeVim = settings.showModeEmoji = settings.showModeTeencode =
            settings.showModeSuggest = settings.showModeLatex = false;
        check(modeMenuItems(settings).empty(), "every mode can be hidden");

        const IBusSettings read = readSettings(parseIni("ShowModeOff=False\nModeOrder=Default,Off\nCycleModeKey=Control+grave Shift_L\n"));
        check(!read.showModeOff && read.showModeSen && read.modeOrder == "Off,Sen,Preedit,Emoji,Suggest,Teencode,Vim,Latex",
              "ShowMode and ModeOrder are read, Default Typing dropped and the order grouped");
        check(read.cycleModeKeys == std::vector<std::string>{"Control+grave"}, "the cycle key is read, a lone modifier left out");
        check(defaultSettings().cycleModeKeys.empty(), "the cycle key is off by default, as in fcitx5");
        check(readSettings(parseIni("[CycleModeKey]\n0=Alt+m\n")).cycleModeKeys == std::vector<std::string>{"Alt+m"}, "fcitx5's key list is read");
        const IBusSettings again = readSettings(parseIni(settingsText(read)));
        check(!again.showModeOff && again.modeOrder == read.modeOrder && again.cycleModeKeys == read.cycleModeKeys, "they round trip");
    }

    void testConvertSettings() {
        const IBusSettings defaults = defaultSettings();
        check(defaults.convertKeys.empty() && defaults.options.convertFrom == "TCVN3 (ABC)" && defaults.options.convertTo == "Unicode",
              "the convert key is off by default and converts TCVN3 to Unicode, as in fcitx5");
        const IBusSettings read =
            readSettings(parseIni("ConvertFrom=VNI Windows\nConvertTo=Unicode\nConvertCase=Title Case\nConvertStripDiacritics=True\n[ConvertKey]\n0=Control+Shift+F6\n"));
        check(read.convertKeys == std::vector<std::string>{"Control+Shift+F6"}, "fcitx5's convert key list is read");
        check(read.options.convertFrom == "VNI Windows" && read.options.convertCase == 4 && read.options.convertStripDiacritics,
              "the charsets, the letter case by fcitx5's name and the diacritics are read");
        check(readSettings(parseIni("ConvertFrom=Klingon\nConvertCase=Shouting\n")).options.convertFrom == "TCVN3 (ABC)", "an unknown charset keeps the default");
        const IBusSettings again = readSettings(parseIni(settingsText(read)));
        check(again.convertKeys == read.convertKeys && again.options.convertFrom == "VNI Windows" && again.options.convertCase == 4 && again.options.convertStripDiacritics,
              "they round trip");
        check(convertsSelection(read, IBUS_KEY_F6, IBUS_CONTROL_MASK | IBUS_SHIFT_MASK) && !convertsSelection(read, IBUS_KEY_F6, IBUS_CONTROL_MASK),
              "the key converts only with its modifiers");
    }

    void testModeMenuKeys() {
        IBusSettings settings = defaultSettings();
        check(opensModeMenu(settings, {}, IBUS_KEY_grave, 0), "` opens the menu");
        check(!opensModeMenu(settings, {}, IBUS_KEY_grave, IBUS_RELEASE_MASK), "its release does not");
        check(!opensModeMenu(settings, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "~ does not open the default menu");
        check(menuKey(settings, IBUS_KEY_q, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_q, 0).mode == MenuMode::Preedit, "q picks underlined typing");
        check(menuKey(settings, IBUS_KEY_e, 0).mode == MenuMode::Off && menuKey(settings, IBUS_KEY_1, 0).mode == MenuMode::Sen, "e and 1 pick their modes");
        check(menuKey(settings, IBUS_KEY_q, IBUS_CONTROL_MASK).kind == MenuKey::Pass, "Ctrl+q picks nothing and goes to the app");
        check(menuKey(settings, IBUS_KEY_grave, 0).kind == MenuKey::TypeMenuKey, "` again types itself");
        check(menuKey(settings, IBUS_KEY_Escape, 0).kind == MenuKey::Close && menuKey(settings, IBUS_KEY_Return, 0).kind == MenuKey::PickCursor, "Esc closes, Enter picks");
        settings.modeMenuKeys = {"Shift+asciitilde"};
        settings.shortcutOff  = "x";
        check(opensModeMenu(settings, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK) && !opensModeMenu(settings, {}, IBUS_KEY_grave, 0), "Shift+~ opens the menu instead of `");
        check(menuKey(settings, IBUS_KEY_x, 0).mode == MenuMode::Off && menuKey(settings, IBUS_KEY_e, 0).kind == MenuKey::Pass, "a changed shortcut picks its mode");
        check(menuKey(settings, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK).kind == MenuKey::TypeMenuKey, "Shift+~ again types ~");
        settings.options.inputMethod = "VIQR";
        check(!opensModeMenu(settings, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "VIQR keeps ~ for its tone");
        settings.options.inputMethod = "Telex";
        check(!opensModeMenu(settings, {{"~", "DauNga"}}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "a custom keymap keeps its keys");
        check(opensModeMenu(settings, {{"s", "DauSac"}}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "other keymap keys leave the menu alone");
        check(menuKey(settings, IBUS_KEY_r, 0).kind == MenuKey::Pass, "r picks nothing, since Default Typing is gone");
        check(menuKey(settings, IBUS_KEY_v, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_v, 0).mode == MenuMode::Vim, "v switches Vim mode, as in fcitx5");
    }

    bool matches(const std::string& key, guint keyval, guint state) {
        const auto chord = parseToggleKey(key);
        return chord && matchesKey(*chord, keyval, state);
    }

    void testKeyMatching() {
        check(!parseToggleKey("Shift_L") && !parseToggleKey("Shift+Shift_L") && !parseToggleKey("space") && !parseToggleKey("Nope+x"), "single and unknown keys");
        check(!parseToggleKey("") && !parseMenuKey(""), "an empty key");
        check(matches("Control+Shift_L", IBUS_KEY_Shift_L, IBUS_CONTROL_MASK), "Ctrl held, Shift pressed");
        check(matches("Control+Shift_L", IBUS_KEY_Shift_L, IBUS_CONTROL_MASK | IBUS_SHIFT_MASK | IBUS_RELEASE_MASK), "Shift released with Ctrl held");
        check(matches("Control+Shift_L", IBUS_KEY_Shift_L, IBUS_CONTROL_MASK | IBUS_MOD2_MASK | IBUS_LOCK_MASK), "NumLock and Caps Lock do not count");
        check(!matches("Control+Shift_L", IBUS_KEY_Shift_R, IBUS_CONTROL_MASK), "the other Shift is another entry");
        check(!matches("Control+Shift_L", IBUS_KEY_Shift_L, IBUS_CONTROL_MASK | IBUS_MOD1_MASK), "Ctrl+Alt+Shift is not Ctrl+Shift");
        check(matches("Alt+Z", IBUS_KEY_z, IBUS_MOD1_MASK) && matches("Alt+z", IBUS_KEY_z, IBUS_MOD1_MASK), "letters match whatever their case");
        check(!matches("Alt+z", IBUS_KEY_Z, IBUS_MOD1_MASK | IBUS_SHIFT_MASK), "Alt+Shift+z is not Alt+z");
        check(matches("Super+space", IBUS_KEY_space, IBUS_MOD4_MASK), "GNOME reports Super as Mod4");
        check(matches("Shift+asciitilde", IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "keysym names as fcitx5 stores them");
        // The US layout puts Meta on the second level of Alt, so Shift then Alt arrives as Meta.
        check(matches("Shift+Alt_L", IBUS_KEY_Meta_L, IBUS_SHIFT_MASK), "Alt pressed with Shift held reads as Meta");
        check(matches("Shift+Alt_L", IBUS_KEY_Meta_L, IBUS_SHIFT_MASK | IBUS_MOD1_MASK | IBUS_RELEASE_MASK), "Meta released with Shift held");
        check(!otherModifierHeld(IBUS_KEY_Meta_R, IBUS_MOD1_MASK | IBUS_RELEASE_MASK), "Meta released alone holds nothing else");
        // GTK 4 can report the Meta bit beside Mod1 while Alt is held.
        check(matches("Alt+Shift_L", IBUS_KEY_Shift_L, IBUS_SHIFT_MASK | IBUS_MOD1_MASK | IBUS_META_MASK | IBUS_RELEASE_MASK), "Shift released with Alt and its Meta bit held");
        check(!otherModifierHeld(IBUS_KEY_Alt_L, IBUS_MOD1_MASK | IBUS_META_MASK | IBUS_RELEASE_MASK), "Alt released with its Meta bit holds nothing else");
        check(matches("Meta+space", IBUS_KEY_space, IBUS_MOD1_MASK), "a Meta chord reads as Alt");
    }

    IBusProperty* findItem(IBusPropList* list, const std::string& key) {
        for (guint i = 0; IBusProperty* item = ibus_prop_list_get(list, i); ++i) {
            if (key == ibus_property_get_key(item))
                return item;
            if (IBusProperty* inner = findItem(ibus_property_get_sub_props(item), key))
                return inner;
        }
        return nullptr;
    }

    bool isChecked(IBusPropList* menu, const std::string& key) {
        IBusProperty* item = findItem(menu, key);
        return item != nullptr && ibus_property_get_state(item) == PROP_STATE_CHECKED;
    }

    void testMenu() {
        IBusSettings settings                           = defaultSettings();
        settings.options.inputMethod                    = "VNI";
        settings.options.capitalizeMacro                = false;
        settings.options.autoCapitalizeAfterPunctuation = true;
        IBusPropList* menu                              = newSettingsMenu(settings);
        g_object_ref_sink(menu);
        check(isChecked(menu, "InputMethod/VNI") && !isChecked(menu, "InputMethod/Telex"), "the menu checks the input method in use");
        check(isChecked(menu, "OutputCharset/Unicode"), "the menu checks the charset in use");
        check(!isChecked(menu, "CapitalizeMacro") && findItem(menu, "CapitalizeMacro") != nullptr, "the menu shows capitalized macros off");
        check(isChecked(menu, "AutoCapitalizeAfterPunctuation") && findItem(menu, "CapitalizeStartOfText") == nullptr,
              "one Auto Capitalize item covers sentences and the start of the text, as in fcitx5");
        check(findItem(menu, SettingsWindowItem) != nullptr, "the menu opens the settings window");
        check(findItem(menu, "SpellCheck") == nullptr, "the menu has no Spell Check item");
        // GNOME Shell closes the menu on some switch clicks and not others; plain items always close it.
        IBusProperty* capitalize  = findItem(menu, "CapitalizeMacro");
        IBusProperty* startOfText = findItem(menu, "AutoCapitalizeAfterPunctuation");
        check(ibus_property_get_prop_type(capitalize) == PROP_TYPE_NORMAL && ibus_property_get_prop_type(startOfText) == PROP_TYPE_NORMAL,
              "on/off settings are plain items, not switches");
        check(g_str_has_prefix(ibus_text_get_text(ibus_property_get_label(capitalize)), "✖ ") && g_str_has_prefix(ibus_text_get_text(ibus_property_get_label(startOfText)), "✔ "),
              "a plain item shows its setting with ✔ or ✖");
        IBusProperty* vietnamese = findItem(menu, InputModeItem);
        check(ibus_property_get_prop_type(vietnamese) == PROP_TYPE_NORMAL && g_str_has_prefix(ibus_text_get_text(ibus_property_get_label(vietnamese)), "✔ ") &&
                  isChecked(menu, InputModeItem),
              "the Vietnamese item is a plain item marked ✔ in Vietnamese");
        check(g_strcmp0(ibus_text_get_text(ibus_property_get_symbol(vietnamese)), "V") == 0, "the top bar symbol is V in Vietnamese");
        g_object_unref(menu);
        IBusPropList* englishMenu = newSettingsMenu(settings, true);
        g_object_ref_sink(englishMenu);
        IBusProperty* englishItem = findItem(englishMenu, InputModeItem);
        check(g_str_has_prefix(ibus_text_get_text(ibus_property_get_label(englishItem)), "✖ ") && !isChecked(englishMenu, InputModeItem),
              "the Vietnamese item is marked ✖ in English");
        check(g_strcmp0(ibus_text_get_text(ibus_property_get_symbol(englishItem)), "E") == 0, "the top bar symbol is E in English");
        g_object_unref(englishMenu);
        for (const char* charset : {"TCVN3 (ABC)", "VNI Windows"}) {
            IBusSettings legacy          = settings;
            legacy.options.outputCharset = charset;
            IBusPropList* legacyMenu     = newSettingsMenu(legacy);
            IBusPropList* legacyEnglish  = newSettingsMenu(legacy, true);
            g_object_ref_sink(legacyMenu);
            g_object_ref_sink(legacyEnglish);
            check(g_strcmp0(ibus_text_get_text(ibus_property_get_symbol(findItem(legacyMenu, InputModeItem))), "V•") == 0 &&
                      g_strcmp0(ibus_text_get_text(ibus_property_get_symbol(findItem(legacyEnglish, InputModeItem))), "E") == 0,
                  std::string("an old charset puts a dot after V, as fcitx5 dots its tray icon: ") + charset);
            g_object_unref(legacyMenu);
            g_object_unref(legacyEnglish);
        }
        IBusSettings combining          = settings;
        combining.options.outputCharset = "Unicode tổ hợp";
        IBusPropList* combiningMenu     = newSettingsMenu(combining);
        g_object_ref_sink(combiningMenu);
        check(g_strcmp0(ibus_text_get_text(ibus_property_get_symbol(findItem(combiningMenu, InputModeItem))), "V") == 0, "combining Unicode has no dot");
        g_object_unref(combiningMenu);
        IBusSettings hiding    = settings;
        hiding.showMenuCharset = hiding.showMenuAutoCapitalize = false;
        IBusPropList* hidden                                   = newSettingsMenu(hiding);
        g_object_ref_sink(hidden);
        check(!ibus_property_get_visible(findItem(hidden, "OutputCharset")) && !ibus_property_get_visible(findItem(hidden, "AutoCapitalizeAfterPunctuation")) &&
                  ibus_property_get_visible(findItem(hidden, "CapitalizeMacro")),
              "a hidden item stays in the menu, marked hidden, since GNOME Shell updates items only by key");
        g_object_unref(hidden);
        const IBusSettings read = readSettings(parseIni("ShowMenuMacro=False\n"));
        check(!read.showMenuMacro && read.showMenuDictionary && !readSettings(parseIni(settingsText(read))).showMenuMacro, "ShowMenu settings are read and written");

        std::string key;
        std::string value;
        check(settingForClick("InputMethod/Telex", true, settings, key, value) && key == "InputMethod" && value == "Telex", "choosing Telex");
        check(!settingForClick("InputMethod/Telex", false, settings, key, value), "a radio item being unchecked changes nothing");
        check(!settingForClick("InputMethod/Custom", true, settings, key, value), "a method the menu does not offer");
        check(settingForClick("OutputCharset/TCVN3 (ABC)", true, settings, key, value) && key == "OutputCharset" && value == "TCVN3 (ABC)", "choosing a charset");
        check(!settingForClick("OutputCharset/Nope", true, settings, key, value), "an unknown charset");
        // The state sent with a plain item is whatever the panel showed, so the saved setting decides.
        check(settingForClick("CapitalizeMacro", false, settings, key, value) && key == "CapitalizeMacro" && value == "True", "turning capitalized macros on");
        check(settingForClick("AutoCapitalizeAfterPunctuation", true, settings, key, value) && value == "False", "turning Auto Capitalize off");
        settings.enableDictionary = false;
        check(settingForClick("EnableDictionary", false, settings, key, value) && value == "True", "turning the dictionary on");
        settings.directTyping = true;
        check(settingForClick("DirectTyping", false, settings, key, value) && key == "DirectTyping" && value == "False", "turning Sen off");
        check(!settingForClick("Mode", true, settings, key, value) && !settingForClick(SettingsWindowItem, true, settings, key, value), "items that are not settings");
    }

    const char* const FcitxSwitches = "[Switches]\n[Switches/0]\nApp=kate\nVietnamese=False\n\n";

    // A new file names the running release as announced already.
    std::string newSettingsText() {
        return withSetting(settingsText(defaultSettings()), "AnnouncedVersion", featureRelease(NGOSEN_IBUS_VERSION));
    }

    void testImport(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        write(paths.fcitxConfigDir + "/ngosen.conf", FcitxSettings);
        write(paths.fcitxConfigDir + "/ngosen-macro-table.conf", FcitxMacros);
        write(paths.fcitxDataDir + "/vietnamese.cm.dict", "người dùng\n");
        write(paths.fcitxConfigDir + "/ngosen-app-rules.conf", "firefox=5\ncode=0\n");
        write(paths.fcitxConfigDir + "/ngosen-app-switch.conf", FcitxSwitches);
        write(paths.fcitxConfigDir + "/ngosen-vim-apps.conf", "kitty\n");
        write(paths.fcitxConfigDir + "/ngosen-teencode-apps.conf", "discord\n");
        write(paths.fcitxConfigDir + "/ngosen-latex-apps.conf", "texstudio\n");
        write(paths.fcitxConfigDir + "/ngosen-web-terminal-apps.conf", "orca\n");
        write(paths.fcitxConfigDir + "/ngosen-emoji-apps.conf", "telegram\n");
        write(paths.fcitxConfigDir + "/ngosen-emoji-off-apps.conf", "kate\n");
        check(prepareSettings(paths), "import succeeds");
        const IniFile settings = parseIni(read(paths.settingsFile()));
        check(settings.top.count("InputMethod") == 1 && settings.top.at("InputMethod") == "VNI", "InputMethod imported");
        check(settings.top.count("Mode") == 0, "Mode not imported");
        check(readSettings(settings).toggleEachApp, "switching each app imported");
        check(settings.top.count("SettingsVersion") == 0, "the fcitx5 SettingsVersion not imported");
        check(read(paths.macroFile()) == FcitxMacros, "macros copied as they are");
        check(read(paths.dictionaryFile()) == "người dùng\n", "the user's dictionary copied");
        check(!fs::exists(paths.keymapFile()), "no keymap file without one to copy");
        check(read(paths.appModesFile()) == "firefox=5\ncode=0\n", "the modes picked for each app copied as they are");
        check(read(paths.appSwitchesFile()) == FcitxSwitches, "the language each app was switched to copied as it is");
        check(read(paths.vimAppsFile()) == "kitty\n", "the apps with Vim mode copied as they are");
        check(read(paths.teencodeAppsFile()) == "discord\n", "the apps with teencode copied as they are");
        check(read(paths.latexAppsFile()) == "texstudio\n", "the apps with LaTeX symbols copied as they are");
        check(read(paths.webTerminalAppsFile()) == "orca\n", "the apps with an xterm.js terminal copied as they are");
        check(read(paths.emojiAppsFile()) == "telegram\n", "the apps with emoji copied as they are");
        // fcitx5 no longer reads its list of apps with emoji turned off, so neither does this edition.
        check(!fs::exists(paths.configDir + "/ngosen-emoji-off-apps.conf"), "the old list of apps without emoji not copied");

        write(paths.fcitxConfigDir + "/ngosen.conf", "InputMethod=Telex\n");
        check(prepareSettings(paths) && parseIni(read(paths.settingsFile())).top.at("InputMethod") == "VNI", "a later run imports nothing");

        write(paths.fcitxConfigDir + "/ngosen.conf", FcitxSettings);
        fs::remove(paths.settingsFile());
        check(prepareSettings(paths) && read(paths.settingsFile()) == newSettingsText(), "a deleted ngosen.conf comes back as the defaults");
    }

    void testNoOverwrite(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        write(paths.fcitxConfigDir + "/ngosen-macro-table.conf", FcitxMacros);
        write(paths.macroFile(), "[Macro/0]\nKey=a\nValue=b\n");
        check(prepareSettings(paths), "prepare with a macro file already there");
        check(read(paths.macroFile()) == "[Macro/0]\nKey=a\nValue=b\n", "an existing file is kept");
    }

    void testDefaults(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        check(prepareSettings(paths), "defaults written");
        check(read(paths.settingsFile()) == newSettingsText(), "nothing to import writes the defaults");
    }

    void testAnnounce(const fs::path& root) {
        check(featureRelease("1.2.1-1") == "1.2" && featureRelease("1.10.0") == "1.10", "a bug-fix release shares its feature release");

        const SettingsPaths fresh = pathsIn(root / "fresh");
        write(fresh.fcitxConfigDir + "/ngosen.conf", "AnnouncedVersion=1.9\n");
        check(prepareSettings(fresh) && releaseToAnnounce(fresh, NGOSEN_IBUS_VERSION).empty(), "a new user has nothing to catch up on");
        check(parseIni(read(fresh.settingsFile())).top.at("AnnouncedVersion") == featureRelease(NGOSEN_IBUS_VERSION), "the fcitx5 edition's release number is not imported");

        const SettingsPaths old = pathsIn(root / "old");
        write(old.importedMark(), "");
        write(old.senDefaultMark(), "");
        write(old.settingsFile(), "InputMethod=VNI\n");
        check(prepareSettings(old) && releaseToAnnounce(old, "1.3.0") == "1.3", "an update from an older release is announced");
        check(parseIni(read(old.settingsFile())).top.at("InputMethod") == "VNI", "the rest of the file is kept");
        check(releaseToAnnounce(old, "1.3.0").empty() && releaseToAnnounce(old, "1.3.2").empty(), "announced once per feature release");
        check(releaseToAnnounce(old, "1.10.0") == "1.10", "releases compare as numbers");
        check(releaseToAnnounce(old, "1.4.0").empty(), "an older release does not announce again");
        check(settingsText(readSettings(parseIni(read(old.settingsFile())))).find("AnnouncedVersion") == std::string::npos, "backups and the settings window leave it out");

        const SettingsPaths broken = pathsIn(root / "broken");
        write(broken.settingsFile(), "InputMethod=VNI\n");
        check(releaseToAnnounce(broken, "1.3.0", [](const std::string&, const std::string&) { return false; }).empty(),
              "nothing is announced when it cannot be recorded, so it is never repeated at each login");
    }

    // Đoán dấu went off by default; a file from before keeps fixing as it was.
    void testGuessingUpgrade(const fs::path& root) {
        const auto upgraded = [&root](const char* name, const char* settings) {
            const SettingsPaths paths = pathsIn(root / name);
            write(paths.settingsFile(), settings);
            write(paths.importedMark(), "");
            write(paths.senDefaultMark(), "");
            check(prepareSettings(paths), std::string("upgrade ") + name);
            return paths;
        };
        SettingsPaths paths = upgraded("guessing-on", "InputMethod=VNI\nGuessDiacritics=True\n");
        IniFile       ini   = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "FixTypos") == "True", "an update turns Đoán dấu off and keeps fixing on");
        check(valueOf(ini, "EmojiBuiltinWords") == "True", "an update keeps the built-in emoji keywords");
        check(valueOf(ini, "InputMethod") == "VNI", "the upgrade keeps the other settings");

        paths = upgraded("guessing-off", "GuessDiacritics=False\n");
        ini   = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "FixTypos") == "False", "Đoán dấu turned off before turns fixing off too");

        write(paths.settingsFile(), withSetting(read(paths.settingsFile()), "GuessDiacritics", "True"));
        check(prepareSettings(paths), "prepare after the upgrade");
        ini = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "True", "the upgrade runs once, so later choices stay");

        // Capitalizing the start of the text became part of Auto Capitalize, once.
        paths = upgraded("capitalize-start", "FixTypos=True\nAutoCapitalizeAfterPunctuation=False\nCapitalizeStartOfText=True\n");
        ini   = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "AutoCapitalizeAfterPunctuation") == "True" && ini.top.count("CapitalizeStartOfText") == 0, "start-of-text capitals turn Auto Capitalize on");
        write(paths.settingsFile(), withSetting(read(paths.settingsFile()), "AutoCapitalizeAfterPunctuation", "False"));
        check(prepareSettings(paths) && valueOf(parseIni(read(paths.settingsFile())), "AutoCapitalizeAfterPunctuation") == "False",
              "Auto Capitalize turned off afterwards stays off");

        // A phrase length saved here stays this edition's choice when fcitx5 has the switch.
        paths = pathsIn(root / "phrases-here");
        write(paths.settingsFile(), "FixTypos=True\nWordPhrases=Off\n");
        write(paths.importedMark(), "");
        write(paths.senDefaultMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=7\nPhraseSuggestions=True\n");
        check(prepareSettings(paths) && readSettings(parseIni(read(paths.settingsFile()))).options.phraseWords == 0, "phrases turned off here stay off");

        // fcitx5 upgrades its own file only when it runs; an older one imported here gets the same upgrade.
        const SettingsPaths oldFcitx = pathsIn(root / "old-fcitx5");
        write(oldFcitx.fcitxConfigDir + "/ngosen.conf",
              "SettingsVersion=2\nGuessDiacritics=False\nWordPhrases=Off\nAutoCapitalizeAfterPunctuation=False\nCapitalizeStartOfText=True\n");
        check(prepareSettings(oldFcitx), "import from an older fcitx5 edition");
        ini = parseIni(read(oldFcitx.settingsFile()));
        check(valueOf(ini, "FixTypos") == "False" && valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "EmojiBuiltinWords") == "True" &&
                  valueOf(ini, "PhraseSuggestions") == "False" && valueOf(ini, "AutoCapitalizeAfterPunctuation") == "True",
              "an older fcitx5 file is upgraded as fcitx5 would");
        const SettingsPaths newFcitx = pathsIn(root / "new-fcitx5");
        write(newFcitx.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=7\nGuessDiacritics=True\nPhraseSuggestions=False\n");
        check(prepareSettings(newFcitx), "import from a current fcitx5 edition");
        ini = parseIni(read(newFcitx.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "True" && valueOf(ini, "FixTypos") == "True" && valueOf(ini, "PhraseSuggestions") == "False" &&
                  valueOf(ini, "EmojiBuiltinWords") == "False",
              "a current fcitx5 file is imported as it is, phrases off included");

        const SettingsPaths fresh = pathsIn(root / "fresh");
        check(prepareSettings(fresh), "a new install");
        ini = parseIni(read(fresh.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "FixTypos") == "True" && valueOf(ini, "EmojiBuiltinWords") == "False",
              "a new install starts with fixing on, Đoán dấu off and no built-in emoji keywords");
        check(valueOf(ini, "AutoCapitalizeAfterPunctuation") == "False" && valueOf(ini, "ShortcutLatex") == "l", "a new install leaves capitals off and has LaTeX on l");

        // fcitx5 writes only what differs from its defaults, and capitals were its default at version 9 only.
        const auto imported = [&root](const char* dir, const char* fcitx) {
            const SettingsPaths at = pathsIn(root / dir);
            write(at.fcitxConfigDir + "/ngosen.conf", fcitx);
            check(prepareSettings(at), std::string("import into ") + dir);
            return parseIni(read(at.settingsFile()));
        };
        check(valueOf(imported("caps-old", "SettingsVersion=7\n"), "AutoCapitalizeAfterPunctuation") == "False", "an fcitx5 user from before keeps capitals off");
        check(valueOf(imported("caps-on", "SettingsVersion=9\n"), "AutoCapitalizeAfterPunctuation") == "True", "an fcitx5 user who started with capitals on keeps them");
        check(valueOf(imported("caps-off", "SettingsVersion=9\nAutoCapitalizeAfterPunctuation=False\n"), "AutoCapitalizeAfterPunctuation") == "False",
              "one who turned them off keeps them off");
        check(valueOf(imported("caps-new", "SettingsVersion=10\n"), "AutoCapitalizeAfterPunctuation") == "False", "a current fcitx5 user has the new default");
        check(valueOf(imported("caps-start", "SettingsVersion=5\nCapitalizeStartOfText=True\n"), "AutoCapitalizeAfterPunctuation") == "True",
              "capitalizing the start of the text still turns capitals on");
        check(valueOf(imported("latex-l-taken", "SettingsVersion=7\nShortcutVim=l\n"), "ShortcutLatex").empty(), "an fcitx5 item already on l keeps it, LaTeX gets no key");
        check(valueOf(imported("latex-l-free", "SettingsVersion=7\n"), "ShortcutLatex") == "l", "otherwise LaTeX takes l");
    }

    // A settings file without an option added later: fcitx5's choice comes over once, else the default.
    void testLaterSettingsCarriedOver(const fs::path& root) {
        const auto retype = [](const SettingsPaths& paths) {
            const auto top = parseIni(read(paths.settingsFile())).top;
            return top.count("RetypeAfterSwitch") != 0 ? top.at("RetypeAfterSwitch") : std::string("missing");
        };
        const auto earlier = [](const SettingsPaths& paths, const char* settings) {
            write(paths.settingsFile(), settings);
            write(paths.importedMark(), "");
        };
        SettingsPaths paths = pathsIn(root / "off-in-fcitx5");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "RetypeAfterSwitch=False\n");
        check(prepareSettings(paths) && retype(paths) == "False", "Cứu chữ turned off in fcitx5 stays off");
        check(parseIni(read(paths.settingsFile())).top.at("InputMethod") == "VNI", "carrying it over keeps the other settings");

        paths = pathsIn(root / "no-fcitx5");
        earlier(paths, "InputMethod=VNI\n");
        check(prepareSettings(paths) && retype(paths) == "True", "Cứu chữ comes on without fcitx5 settings");

        paths = pathsIn(root / "already-set");
        earlier(paths, "RetypeAfterSwitch=False\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "RetypeAfterSwitch=True\n");
        check(prepareSettings(paths) && retype(paths) == "False", "a choice made in this edition is kept");

        paths = pathsIn(root / "newer-options");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "EnableMacroInOffMode=True\nDoubleSpaceToPeriod=True\nDoubleHyphenToEmDash=True\n");
        check(prepareSettings(paths), "options added after the import are carried over");
        const IBusSettings carried = readSettings(parseIni(read(paths.settingsFile())));
        check(carried.options.enableMacroInOffMode, "macros in English turned on in fcitx5 comes over");
        check(carried.options.doubleSpaceToPeriod && carried.options.doubleHyphenToEmDash, "punctuation turned on in fcitx5 comes over");

        paths = pathsIn(root / "mode-menu");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "ShowModeOff=False\nShowMenuCharset=False\nUiLanguage=English\nModeOrder=Off,Sen\n[CycleModeKey]\n0=Control+grave\n");
        check(prepareSettings(paths), "mode menu settings added after the import are carried over");
        const IBusSettings menu = readSettings(parseIni(read(paths.settingsFile())));
        check(!menu.showModeOff && menu.modeOrder == "Off,Sen,Preedit,Emoji,Suggest,Teencode,Vim,Latex" && menu.cycleModeKeys == std::vector<std::string>{"Control+grave"},
              "the mode menu set up in fcitx5 comes over");
        check(!menu.showMenuCharset && menu.showMenuCapitalizeMacro, "items hidden from the fcitx5 tray menu stay hidden");
        check(menu.uiLanguage == "English", "the interface language picked in fcitx5 comes over");

        paths = pathsIn(root / "latex-l-taken-here");
        earlier(paths, "ShortcutOff=l\n");
        check(prepareSettings(paths) && valueOf(parseIni(read(paths.settingsFile())), "ShortcutLatex").empty() &&
                  readSettings(parseIni(read(paths.settingsFile()))).shortcutOff == "l",
              "an item already on l keeps it after the update, LaTeX gets no key");
        paths = pathsIn(root / "latex-l-free-here");
        earlier(paths, "ShortcutOff=e\n");
        check(prepareSettings(paths) && valueOf(parseIni(read(paths.settingsFile())), "ShortcutLatex") == "l", "otherwise the update puts LaTeX on l");

        paths = pathsIn(root / "toggle-scope");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "ToggleScope=Each app\n");
        check(prepareSettings(paths) && readSettings(parseIni(read(paths.settingsFile()))).toggleEachApp, "switching each app, as set in fcitx5, comes over");
        paths = pathsIn(root / "toggle-scope-update");
        earlier(paths, "InputMethod=VNI\n");
        check(prepareSettings(paths) && !readSettings(parseIni(read(paths.settingsFile()))).toggleEachApp, "an update without fcitx5 switches every app");

        paths = pathsIn(root / "macro-chosen-here");
        earlier(paths, "EnableMacroInOffMode=False\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "EnableMacroInOffMode=True\n");
        check(prepareSettings(paths) && !readSettings(parseIni(read(paths.settingsFile()))).options.enableMacroInOffMode, "macros in English chosen in this edition are kept");

        paths = pathsIn(root / "macro-no-fcitx5");
        earlier(paths, "InputMethod=VNI\n");
        check(prepareSettings(paths) && parseIni(read(paths.settingsFile())).top.count("EnableMacroInOffMode") != 0 &&
                  !readSettings(parseIni(read(paths.settingsFile()))).options.enableMacroInOffMode,
              "macros in English take the default without fcitx5 settings");

        // This edition has its own switch key, so an earlier file without one keeps Ctrl+Shift.
        paths = pathsIn(root / "toggle-key");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "ToggleKey=Shift+Alt_L Shift+Alt_R Alt+Shift_L Alt+Shift_R\n");
        check(prepareSettings(paths) && readSettings(parseIni(read(paths.settingsFile()))).toggleKeys == defaultToggleKeys(),
              "fcitx5's switch key does not replace this edition's");
    }

    // A run killed after any write leaves files the next run finishes into the same result.
    void testKilledHalfway(const fs::path& root) {
        const auto fill = [](const SettingsPaths& paths) {
            write(paths.fcitxConfigDir + "/ngosen.conf", FcitxSettings);
            write(paths.fcitxConfigDir + "/ngosen-macro-table.conf", FcitxMacros);
            write(paths.fcitxConfigDir + "/ngosen-custom-keymap.conf", "[CustomKeymap/0]\nKey=z\nValue=XoaDauThanh\n");
            write(paths.fcitxDataDir + "/vietnamese.cm.dict", "từ\n");
        };
        const auto result = [](const SettingsPaths& paths) {
            return read(paths.settingsFile()) + read(paths.macroFile()) + read(paths.keymapFile()) + read(paths.dictionaryFile()) + read(paths.importedMark());
        };
        const SettingsPaths clean = pathsIn(root / "clean");
        fill(clean);
        prepareSettings(clean);
        for (int stopAt = 0; stopAt < 6; ++stopAt) {
            const SettingsPaths paths = pathsIn(root / std::to_string(stopAt));
            fill(paths);
            int        writes = 0;
            const bool done = prepareSettings(paths, [&](const std::string& path, const std::string& content) { return writes++ < stopAt && writeFileAtomically(path, content); });
            check(!done && !fs::exists(paths.importedMark()), "stopped after " + std::to_string(stopAt) + " writes");
            prepareSettings(paths);
            check(result(paths) == result(clean), "finished after stopping at write " + std::to_string(stopAt));
        }
    }

    void testSenDefault(const fs::path& root) {
        const SettingsPaths fresh = pathsIn(root / "fresh");
        check(prepareSettings(fresh) && readSettings(parseIni(read(fresh.settingsFile()))).directTyping, "a new user types with Sen");
        check(fs::exists(fresh.senDefaultMark()), "a new user is not switched again");

        const SettingsPaths old = pathsIn(root / "old");
        write(old.settingsFile(), "InputMethod=VNI\nDirectTyping=False\n");
        write(old.importedMark(), "");
        check(prepareSettings(old), "an older file is prepared");
        const IniFile once = parseIni(read(old.settingsFile()));
        check(once.top.at("DirectTyping") == "True" && once.top.at("InputMethod") == "VNI", "an older file is switched to Sen once, the rest kept");
        check(fs::exists(old.senDefaultMark()), "the switch is marked done");

        write(old.settingsFile(), "InputMethod=VNI\nDirectTyping=False\n");
        check(prepareSettings(old) && parseIni(read(old.settingsFile())).top.at("DirectTyping") == "False", "Sen turned off after the switch stays off");

        for (const auto& [mode, sen] : {std::pair{"Preedit", false}, {"Emoji Picker", false}, {"Sen", true}, {"OFF", true}}) {
            const SettingsPaths fcitx = pathsIn(root / (std::string("fcitx-") + mode));
            write(fcitx.fcitxConfigDir + "/ngosen.conf", std::string("InputMethod=VNI\nMode=") + mode + "\n");
            check(prepareSettings(fcitx) && readSettings(parseIni(read(fcitx.settingsFile()))).directTyping == sen, std::string("the fcitx5 mode is kept on import: ") + mode);
        }
    }

    void testDuplicateLayout(const fs::path& root) {
        using Sources = std::vector<InputSource>;
        const InputSource us{"xkb", "us"}, fr{"xkb", "fr"}, ngosen{"ibus", "ngosen"}, other{"ibus", "bamboo"};
        check(withoutDuplicateLayout({us, ngosen}) == Sources{ngosen}, "the US layout next to Ngó Sen goes");
        check(withoutDuplicateLayout({fr, us, ngosen}) == Sources{fr, ngosen}, "another language's layout stays");
        check(withoutDuplicateLayout({us, other}) == Sources{us, other}, "without Ngó Sen nothing goes");

        Sources                stored;
        bool                   readable = true;
        int                    writes   = 0;
        const InputSourceStore store{[&]() { return readable ? std::optional<Sources>(stored) : std::nullopt; },
                                     [&](const Sources& sources) {
                                         ++writes;
                                         stored = sources;
                                         return true;
                                     }};

        const SettingsPaths    noKey = pathsIn(root / "no-key");
        stored                       = {us, ngosen};
        check(dropDuplicateLayoutOnce(noKey, false, store) && stored == Sources{us, ngosen}, "without a toggle key the US layout stays");
        check(dropDuplicateLayoutOnce(noKey, true, store) && stored == Sources{us, ngosen}, "a toggle key turned on later keeps the US layout");

        const SettingsPaths early = pathsIn(root / "early");
        stored                    = {us};
        check(dropDuplicateLayoutOnce(early, true, store) && stored == Sources{us}, "before Ngó Sen is a source nothing changes");
        stored = {us, ngosen};
        check(dropDuplicateLayoutOnce(early, true, store) && stored == Sources{ngosen}, "once Ngó Sen is added the US layout goes");
        stored = {us, ngosen};
        check(dropDuplicateLayoutOnce(early, true, store) && stored == Sources{us, ngosen}, "a US layout added back stays");

        const SettingsPaths elsewhere = pathsIn(root / "elsewhere");
        readable                      = false;
        writes                        = 0;
        check(dropDuplicateLayoutOnce(elsewhere, true, store) && writes == 0, "without GNOME's settings nothing is written");
        readable = true;
        stored   = {us, ngosen};
        check(dropDuplicateLayoutOnce(elsewhere, true, store) && stored == Sources{ngosen}, "a desktop that gains GNOME's settings still gets the change");

        stored                   = {us, ngosen};
        const FileWriter noWrite = [](const std::string&, const std::string&) { return false; };
        check(!dropDuplicateLayoutOnce(pathsIn(root / "failing"), true, store, noWrite) && stored == Sources{us, ngosen}, "an unwritable mark leaves the sources alone");
    }

} // namespace

int main() {
    Init();
    char        pattern[] = "/tmp/ngosen-config-XXXXXX";
    const char* dir       = mkdtemp(pattern);
    if (dir == nullptr)
        return 2;
    const fs::path root(dir);
    testValues();
    testLists();
    testEmojiWords();
    testSettings();
    testOneSetting();
    testToggleKeys();
    testModeMenuSettings();
    testConvertSettings();
    testModeMenuKeys();
    testModeMenuOrder();
    testKeyMatching();
    testMenu();
    testImport(root / "import");
    testNoOverwrite(root / "keep");
    testDefaults(root / "defaults");
    testAnnounce(root / "announce");
    testKilledHalfway(root / "killed");
    testLaterSettingsCarriedOver(root / "later");
    testGuessingUpgrade(root / "guessing");
    testSenDefault(root / "sen");
    testDuplicateLayout(root / "sources");
    fs::remove_all(root);
    if (failures == 0)
        std::cout << "all settings checks passed\n";
    return failures == 0 ? 0 : 1;
}
