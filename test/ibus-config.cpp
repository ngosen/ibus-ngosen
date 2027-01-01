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
        check(sameOptions(defaults, expected), "the defaults are the core's");
        check(defaults.options.retypeAfterSwitch, "Cứu chữ is on by default, as in fcitx5");
        check(defaults.options.retoneSelection, "RetoneSelection is on by default, as in fcitx5");
        check(defaults.options.rawWordAfterSlash, "RawWordAfterSlash is on by default, as in fcitx5");

        const IBusSettings read = readSettings(parseIni(FcitxSettings));
        check(read.options.inputMethod == "VNI", "InputMethod is read");
        check(read.options.w2u == 2, "W2U is read by name");
        check(read.options.doubleSpaceToPeriod && read.options.doubleHyphenToEmDash, "the punctuation options are read");
        check(defaults.options.enableMacroInOffMode, "macros in English are on by default, as in fcitx5");
        check(read.options.enableMacroInOffMode, "EnableMacroInOffMode is read");
        check(!readSettings(parseIni("EnableMacroInOffMode=False\n")).options.enableMacroInOffMode, "EnableMacroInOffMode off is read");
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
        changed.options.enableMacroInOffMode = false;
        changed.enableDictionary             = true;
        changed.enableCustomKeymap           = true;
        changed.directTyping                 = true;
        const std::string text               = settingsText(changed);
        check(sameOptions(readSettings(parseIni(text)), changed), "settings round trip");
        check(!readSettings(parseIni(text)).options.retoneSelection, "RetoneSelection round trip");
        check(!readSettings(parseIni(text)).options.rawWordAfterSlash, "RawWordAfterSlash round trip");
        check(!readSettings(parseIni(text)).options.retypeAfterSwitch, "RetypeAfterSwitch round trip");
        check(!readSettings(parseIni(text)).options.enableMacroInOffMode, "EnableMacroInOffMode round trip");
        check(parseIni(text).top.size() == 51, "the file has every key");
        {
            IBusSettings guessing                     = defaultSettings();
            guessing.options.guessDiacritics          = false;
            guessing.options.guessInTerminals         = true;
            guessing.options.learnDiacritics          = false;
            guessing.options.chatShorthand            = false;
            guessing.options.chatShorthandInTerminals = true;
            const std::string  written                = settingsText(guessing);
            const IniFile      ini                    = parseIni(written);
            const IBusSettings read                   = readSettings(ini);
            check(!read.options.guessDiacritics && read.options.guessInTerminals && !read.options.learnDiacritics, "Đoán dấu's settings round trip");
            check(!read.options.chatShorthand && read.options.chatShorthandInTerminals, "chat abbreviation settings round trip");
            for (const char* removed : {"GuessFixStrength", "WideFixing", "KeepAfter", "WordPhrases", "EmojiPickKeys", "EmojiShown", "DdFreeStyle"})
                check(ini.top.count(removed) == 0, std::string(removed) + " is no longer a setting, as in fcitx5");
            const IBusSettings fresh = defaultSettings();
            check(!fresh.options.guessDiacritics && !fresh.options.fixTypos && fresh.options.learnDiacritics && !fresh.options.chatShorthand,
                  "learning is on by default, Đoán dấu, fixing and chat abbreviations off, as in the fcitx5 edition");
            // Choices fcitx5 took away keep the core's fixed values, whatever an old file says.
            const IBusSettings old = readSettings(parseIni("GuessFixStrength=Cautious\nWideFixing=False\nKeepAfter=Once\nDdFreeStyle=False\n"));
            check(old.options.guessFixStrength == 2 && old.options.wideFixing && old.options.keepAfter == 1 && old.options.ddFreeStyle,
                  "removed choices take the fixed values, as in fcitx5");
            check(readSettings(parseIni("AutoCapitalizeAfterPunctuation=True\n")).options.capitalizeStartOfText &&
                      readSettings(parseIni("AutoCapitalizeAfterPunctuation=False\nCapitalizeStartOfText=True\n")).options.capitalizeStartOfText &&
                      !readSettings(parseIni("AutoCapitalizeAfterPunctuation=True\nCapitalizeStartOfText=False\n")).options.capitalizeStartOfText,
                  "line capitals are a setting of their own, and follow sentence capitals only when missing");
        }
        {
            IBusSettings changed     = defaultSettings();
            changed.options.fixTypos = false;
            const IniFile      ini   = parseIni(settingsText(changed));
            const IBusSettings read  = readSettings(ini);
            check(valueOf(ini, "FixTypos") == "False", "the new settings are written by fcitx5's labels");
            check(!read.options.fixTypos, "the new settings round trip");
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
        check(readSettings(parseIni("ModeMenuKey=Shift+asciitilde\n")).modeMenuKeys == std::vector<std::string>{"Shift+asciitilde"}, "Shift+~ opens the menu");
        check(readSettings(parseIni("ModeMenuKey=\n")).modeMenuKeys.empty(), "an empty menu key turns the menu off");
        check(readSettings(parseIni("ModeMenuKey=Shift_L Nope\n")).modeMenuKeys == std::vector<std::string>{"grave"}, "a lone modifier falls back to `");
        check(readSettings(parseIni(std::string(FcitxSettings) + "[ModeMenuKey]\n0=apostrophe\n")).modeMenuKeys == std::vector<std::string>{"apostrophe"},
              "the fcitx5 edition's menu key list is imported");
        IBusSettings changed     = defaults;
        changed.modeMenuKeys     = {};
        changed.showModeVim      = true;
        changed.toggleEachApp    = true;
        changed.showModeTeencode = true;
        changed.showModeLatex    = true;
        const IBusSettings rt    = readSettings(parseIni(settingsText(changed)));
        check(rt.modeMenuKeys.empty(), "an empty menu key round trips");
        check(rt.showModeVim && rt.showModeTeencode && rt.showModeLatex, "the switches shown in the menu round trip");
        check(!defaults.showModeLatex && !defaults.showModeVim && !defaults.showModeTeencode, "the switches are hidden from the menu by default, as in fcitx5");
        check(!defaults.options.autoCapitalizeAfterPunctuation && !defaults.options.capitalizeStartOfText, "a new install does not capitalize, as in fcitx5");
        check(rt.toggleEachApp && parseIni(settingsText(changed)).top.at("ToggleScope") == "Each app", "ToggleScope round trip by fcitx5's label");
        check(!defaultSettings().toggleEachApp, "the toggle key switches every app by default, as in fcitx5");
        const IBusSettings old = readSettings(parseIni("ShortcutDefault=r\nShowModeDefault=False\nModeOrder=Sen,Preedit,Emoji,Off,Default\n"));
        check(sameOptions(old, defaults), "a config saved with Default Typing still reads");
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
        using M                   = MenuMode;
        IBusSettings settings     = defaultSettings();
        settings.showModeTeencode = true;
        settings.showModeVim      = true;
        settings.showModeLatex    = true;
        const std::vector<MenuMode> all{M::Sen, M::Preedit, M::Off, M::Teencode, M::Vim, M::Latex};
        check(menuModes(settings) == all, "the typing modes come first, then the switches for an app, as in fcitx5");
        check(labelOf(modeMenuItems(settings, {false, true}), M::Teencode) == "Teencode: on" && labelOf(modeMenuItems(settings, {}), M::Teencode) == "Teencode: off",
              "the teencode item says whether the app keeps teencode");
        check(menuKey(settings, IBUS_KEY_t, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_t, 0).mode == M::Teencode, "t picks the teencode item, as in fcitx5");
        settings.options.autoNonVnRestore = false;
        check(!hasMode(settings, M::Teencode), "teencode needs words to go back to their keys, so it leaves the menu without it");
        check(!hasMode(settings, M::Teencode) && labelOf(modeMenuItems(settings, {false, true}), M::Teencode).empty(), "even for an app that has it on");
        settings.options.autoNonVnRestore = true;
        check(labelOf(modeMenuItems(settings, {false}), M::Vim) == "Vim mode: off" && labelOf(modeMenuItems(settings, {true}), M::Vim) == "Vim mode: on",
              "the Vim item says whether the app has Vim mode");
        check(labelOf(modeMenuItems(settings, {}), M::Latex) == "LaTeX symbols: off" && labelOf(modeMenuItems(settings, {false, false, true}), M::Latex) == "LaTeX symbols: on",
              "the LaTeX item says whether the app turns commands into symbols");
        check(menuKey(settings, IBUS_KEY_l, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_l, 0).mode == M::Latex, "l picks the LaTeX item, as in fcitx5");
        settings.showModeLatex = false;
        check(!hasMode(settings, M::Latex) && menuKey(settings, IBUS_KEY_l, 0).kind == MenuKey::Pass, "the LaTeX item can be hidden");
        check(menuKey(settings, IBUS_KEY_l, 0, {false, false, true}).mode == M::Latex, "l still turns LaTeX symbols off in an app that has them on");
        IBusLookupTable* table = newModeMenuTable(modeMenuItems(settings), 0);
        check(std::string(ibus_text_get_text(ibus_lookup_table_get_label(table, 2))) == "e.", "each item shows its key");
        g_object_unref(g_object_ref_sink(table));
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
        settings.showModeVim  = true;
        check(opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_grave, 0), "` opens the menu");
        check(!opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_grave, IBUS_RELEASE_MASK), "its release does not");
        check(!opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "~ does not open the default menu");
        check(menuKey(settings, IBUS_KEY_q, 0).kind == MenuKey::Pick && menuKey(settings, IBUS_KEY_q, 0).mode == MenuMode::Preedit, "q picks underlined typing");
        check(menuKey(settings, IBUS_KEY_e, 0).mode == MenuMode::Off && menuKey(settings, IBUS_KEY_1, 0).mode == MenuMode::Sen, "e and 1 pick their modes");
        check(menuKey(settings, IBUS_KEY_q, IBUS_CONTROL_MASK).kind == MenuKey::Pass, "Ctrl+q picks nothing and goes to the app");
        check(menuKey(settings, IBUS_KEY_grave, 0).kind == MenuKey::TypeMenuKey, "` again types itself");
        {
            IBusSettings q      = settings;
            q.modeMenuKeys      = {"q"};
            const MenuKey typed = menuKey(q, IBUS_KEY_f, 0);
            check(typed.kind == MenuKey::TypeMenuKey && typed.typed == IBUS_KEY_q, "with q as the menu key, f types q, as in fcitx5");
            check(menuKey(q, IBUS_KEY_q, 0).mode == MenuMode::Preedit, "q still picks underlined typing");
            check(menuKey(settings, IBUS_KEY_f, 0).kind == MenuKey::Pass, "f types itself when the menu key is not taken by an item");
        }
        check(menuKey(settings, IBUS_KEY_Escape, 0).kind == MenuKey::Close && menuKey(settings, IBUS_KEY_Return, 0).kind == MenuKey::PickCursor, "Esc closes, Enter picks");
        settings.modeMenuKeys = {"Shift+asciitilde"};
        check(opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK) &&
                  !opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_grave, 0),
              "Shift+~ opens the menu instead of `");
        check(menuKey(settings, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK).kind == MenuKey::TypeMenuKey, "Shift+~ again types ~");
        settings.options.inputMethod = "VIQR";
        check(!opensModeMenu(settings, settings.options.inputMethod, {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "VIQR keeps ~ for its tone");
        settings.options.inputMethod = "Telex";
        check(!opensModeMenu(settings, settings.options.inputMethod, {{"~", "DauNga"}}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "a custom keymap keeps its keys");
        check(!opensModeMenu(settings, "VIQR", {}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "an app with VIQR of its own keeps ~ too");
        check(opensModeMenu(settings, settings.options.inputMethod, {{"s", "DauSac"}}, IBUS_KEY_asciitilde, IBUS_SHIFT_MASK), "other keymap keys leave the menu alone");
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
        check(holdsOnlyCtrlShift(IBUS_KEY_Shift_L, IBUS_CONTROL_MASK) && holdsOnlyCtrlShift(IBUS_KEY_Control_R, IBUS_SHIFT_MASK | IBUS_MOD2_MASK), "Ctrl+Shift in either order");
        check(!holdsOnlyCtrlShift(IBUS_KEY_Shift_L, IBUS_MOD1_MASK), "Alt+Shift is not Ctrl+Shift");
        check(!holdsOnlyCtrlShift(IBUS_KEY_Shift_L, IBUS_CONTROL_MASK | IBUS_MOD1_MASK), "Ctrl+Alt+Shift is not Ctrl+Shift");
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
        IBusSettings settings        = defaultSettings();
        settings.options.inputMethod = "VNI";
        settings.options.enableMacro = false;
        IBusPropList* menu           = newSettingsMenu(settings);
        g_object_ref_sink(menu);
        check(isChecked(menu, "InputMethod/VNI") && !isChecked(menu, "InputMethod/Telex"), "the menu checks the input method in use");
        check(isChecked(menu, "OutputCharset/Unicode"), "the menu checks the charset in use");
        check(!isChecked(menu, "EnableMacro") && findItem(menu, "EnableMacro") != nullptr, "the menu shows macros off");
        check(findItem(menu, SettingsWindowItem) != nullptr, "the menu opens the settings window");
        check(findItem(menu, "SpellCheck") == nullptr, "the menu has no Spell Check item");
        // GNOME Shell closes the menu on some switch clicks and not others; plain items always close it.
        IBusProperty* macro = findItem(menu, "EnableMacro");
        check(ibus_property_get_prop_type(macro) == PROP_TYPE_NORMAL, "an on/off setting is a plain item, not a switch");
        check(g_str_has_prefix(ibus_text_get_text(ibus_property_get_label(macro)), "✖ "), "a plain item shows its setting with ✔ or ✖");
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

        const auto    textOf  = [](IBusText* text) { return std::string(ibus_text_get_text(text)); };
        IBusPropList* ownMenu = newSettingsMenu(settings, false, {"Telex", "TCVN3 (ABC)"});
        g_object_ref_sink(ownMenu);
        check(textOf(ibus_property_get_label(findItem(ownMenu, "InputMethod"))).find("(Telex ") != std::string::npos &&
                  textOf(ibus_property_get_label(findItem(ownMenu, "OutputCharset"))).find("(TCVN3 (ABC) ") != std::string::npos,
              "the menu names what the app has of its own");
        check(isChecked(ownMenu, "InputMethod/VNI") && isChecked(ownMenu, "OutputCharset/Unicode"), "the shared choices, which the menu changes, stay checked");
        check(textOf(ibus_property_get_symbol(findItem(ownMenu, InputModeItem))) == "V•", "the dot follows the app's own charset");
        g_object_unref(ownMenu);
        IBusPropList* sameMenu = newSettingsMenu(settings, false, {"VNI", "Unicode"});
        IBusPropList* plain    = newSettingsMenu(settings);
        g_object_ref_sink(sameMenu);
        g_object_ref_sink(plain);
        check(textOf(ibus_property_get_label(findItem(sameMenu, "InputMethod"))) == textOf(ibus_property_get_label(findItem(plain, "InputMethod"))),
              "an app with the shared method adds nothing to the menu");
        g_object_unref(sameMenu);
        g_object_unref(plain);

        std::string key;
        std::string value;
        check(settingForClick("InputMethod/Telex", true, settings, key, value) && key == "InputMethod" && value == "Telex", "choosing Telex");
        check(!settingForClick("InputMethod/Telex", false, settings, key, value), "a radio item being unchecked changes nothing");
        check(!settingForClick("InputMethod/Custom", true, settings, key, value), "a method the menu does not offer");
        check(settingForClick("OutputCharset/TCVN3 (ABC)", true, settings, key, value) && key == "OutputCharset" && value == "TCVN3 (ABC)", "choosing a charset");
        check(!settingForClick("OutputCharset/Nope", true, settings, key, value), "an unknown charset");
        // The state sent with a plain item is whatever the panel showed, so the saved setting decides.
        check(settingForClick("EnableMacro", true, settings, key, value) && key == "EnableMacro" && value == "True", "turning macros on");
        check(!settingForClick("Mode", true, settings, key, value) && !settingForClick(SettingsWindowItem, true, settings, key, value), "items that are not settings");
    }

    // Emoji suggestions, the suggestion box and sayings are gone; a file from a release that had them still loads.
    const char* const RemovedKeys    = "EmojiSuggestions=True\nYahooEmoticons=True\nEmojiPlacement=Instead of the word\nEnglishEmojiKeywords=True\n"
                                       "EmojiBuiltinWords=True\nEmojiOfferAt=After each word\nGuessSayings=True\nPhraseSuggestions=True\nWordPhrases=2 words\n"
                                       "ShortcutEmoji=w\nShortcutSuggest=g\nShowModeEmoji=True\nShowModeSuggest=True\n";
    const char* const RemovedNames[] = {"EmojiSuggestions",  "YahooEmoticons", "EmojiPlacement", "EnglishEmojiKeywords", "EmojiBuiltinWords", "EmojiOfferAt",   "GuessSayings",
                                        "PhraseSuggestions", "WordPhrases",    "ShortcutEmoji",  "ShortcutSuggest",      "ShowModeEmoji",     "ShowModeSuggest"};

    void              testRemovedSettings(const fs::path& root) {
        const std::string  old    = std::string("InputMethod=VNI\nFreeMarking=False\nGuessDiacritics=True\nFixTypos=True\nShowModeVim=False\n") + RemovedKeys;
        const IBusSettings loaded = readSettings(parseIni(old));
        check(loaded.options.inputMethod == "VNI" && !loaded.options.freeMarking && loaded.options.guessDiacritics && !loaded.showModeVim,
                           "a file with removed keys keeps every other value");
        const IniFile written = parseIni(settingsText(loaded));
        for (const char* removed : RemovedNames)
            check(written.top.count(removed) == 0, std::string(removed) + " is no longer written");

        // The engine leaves the old lines where they are and adds none of them.
        SettingsPaths paths = pathsIn(root / "kept");
        write(paths.settingsFile(), old);
        write(paths.importedMark(), "");
        write(paths.senDefaultMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", std::string("SettingsVersion=7\n") + RemovedKeys);
        check(prepareSettings(paths), "prepare a file with removed keys");
        const IniFile kept = parseIni(read(paths.settingsFile()));
        check(valueOf(kept, "EmojiSuggestions") == "True" && valueOf(kept, "GuessSayings") == "True" && valueOf(kept, "InputMethod") == "VNI",
                           "the removed lines stay in the file as they were");

        paths = pathsIn(root / "not-added");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        write(paths.senDefaultMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", std::string("SettingsVersion=7\n") + RemovedKeys);
        check(prepareSettings(paths), "upgrade a file from before fixing typos");
        const IniFile upgraded = parseIni(read(paths.settingsFile()));
        for (const char* removed : RemovedNames)
            check(upgraded.top.count(removed) == 0, std::string(removed) + " is not added to an older file");

        paths = pathsIn(root / "imported");
        write(paths.fcitxConfigDir + "/ngosen.conf", std::string("SettingsVersion=3\nInputMethod=VNI\n") + RemovedKeys);
        write(paths.fcitxConfigDir + "/ngosen-emoji-words.conf", "[Words/0]\nKeyword=sếp\nEmoji=👔\n");
        write(paths.fcitxConfigDir + "/ngosen-emoji-apps.conf", "telegram\n");
        write(paths.fcitxConfigDir + "/ngosen-suggest-apps.conf", "kate\n");
        check(prepareSettings(paths), "import from an fcitx5 edition with emoji and word suggestions");
        const IniFile imported = parseIni(read(paths.settingsFile()));
        check(valueOf(imported, "InputMethod") == "VNI", "the rest of the fcitx5 settings come over");
        for (const char* removed : RemovedNames)
            check(imported.top.count(removed) == 0, std::string(removed) + " is not imported");
        for (const char* name : {"ngosen-emoji-words.conf", "ngosen-emoji-apps.conf", "ngosen-suggest-apps.conf"})
            check(!fs::exists(paths.configDir + "/" + name), std::string(name) + " is not copied");
    }

    // A file that still shows these items, with Đoán dấu on, gets neither of them.
    void testMenuWithoutRemovedItems() {
        const IBusSettings settings = readSettings(parseIni(std::string("GuessDiacritics=True\nShowModeTeencode=True\nShowModeVim=True\nShowModeLatex=True\n") + RemovedKeys));
        const auto         items    = modeMenuItems(settings);
        for (const auto& item : items)
            check(item.label.find("Emoji") == std::string::npos && item.label.find("Word suggestions") == std::string::npos, "no removed item in the menu: " + item.label);
        check(items.size() == 6, "the menu has the typing modes, teencode, Vim mode and LaTeX symbols");
        check(menuKey(settings, IBUS_KEY_w, 0).kind == MenuKey::Pass && menuKey(settings, IBUS_KEY_g, 0).kind == MenuKey::Pass,
              "w and g pick nothing, so they close the menu and type");
    }

    // Settings that chose what the menus show, their keys and order, and BackspaceRemovesTone, as an older release wrote them.
    const char* const        DroppedKeys    = "ShortcutSen=a\nShortcutPreedit=b\nShortcutOff=x\nShortcutVim=m\nShortcutTeencode=k\nShortcutLatex=\n"
                                              "ShowModeSen=False\nShowModePreedit=False\nShowModeOff=False\nModeOrder=Off,Preedit,Sen,Latex,Vim,Teencode\n"
                                              "CycleModeKey=Control+grave\nBackspaceRemovesTone=True\nShowMenuInputMethod=False\nShowMenuCharset=False\n"
                                              "ShowMenuMacro=False\nShowMenuCapitalizeMacro=False\nShowMenuAutoCapitalize=False\nShowMenuAutoRestore=False\n"
                                              "ShowMenuDictionary=False\n";
    const char* const        DroppedNames[] = {"ShortcutSen",
                                               "ShortcutPreedit",
                                               "ShortcutOff",
                                               "ShortcutVim",
                                               "ShortcutTeencode",
                                               "ShortcutLatex",
                                               "ShowModeSen",
                                               "ShowModePreedit",
                                               "ShowModeOff",
                                               "ModeOrder",
                                               "CycleModeKey",
                                               "BackspaceRemovesTone",
                                               "ShowMenuInputMethod",
                                               "ShowMenuCharset",
                                               "ShowMenuMacro",
                                               "ShowMenuCapitalizeMacro",
                                               "ShowMenuAutoCapitalize",
                                               "ShowMenuAutoRestore",
                                               "ShowMenuDictionary"};

    std::vector<std::string> topItems(IBusPropList* menu) {
        std::vector<std::string> keys;
        for (guint i = 0; IBusProperty* item = ibus_prop_list_get(menu, i); ++i)
            keys.emplace_back(ibus_property_get_key(item));
        return keys;
    }

    // The tray menu and the ` menu are the same for everyone, as in the fcitx5 edition.
    void testFixedMenus(const fs::path& root) {
        const IBusSettings old = readSettings(
            parseIni(std::string("InputMethod=VNI\nFreeMarking=False\nShowModeVim=False\nShowModeTeencode=True\nShowModeLatex=True\nLockWordModifier=Alt\n") + DroppedKeys));
        IBusPropList* tray = newSettingsMenu(old);
        g_object_ref_sink(tray);
        check(topItems(tray) == std::vector<std::string>{InputModeItem, "InputMethod", "OutputCharset", "EnableMacro", SaveTypingLogItem, AppSettingsItem, SettingsWindowItem},
              "the tray menu has its seven items in order");
        bool allShown = true;
        for (guint i = 0; IBusProperty* item = ibus_prop_list_get(tray, i); ++i)
            allShown = allShown && ibus_property_get_visible(item) == (std::string(ibus_property_get_key(item)) != AppSettingsItem);
        check(allShown, "an item hidden by an older release shows again, and only the item for an app without a name is hidden");
        IBusPropList* named = newSettingsMenu(old, false, {}, true);
        g_object_ref_sink(named);
        // GNOME Shell updates the item it has with the new one, so showing it must pass that way.
        IBusProperty* item = findItem(tray, AppSettingsItem);
        check(ibus_property_update(item, findItem(named, AppSettingsItem)) && ibus_property_get_visible(item), "the item for the app shows once the app has a name");
        g_object_unref(named);
        g_object_unref(tray);
        std::string key;
        std::string value;
        for (const char* gone : {"DirectTyping", "CapitalizeMacro", "AutoCapitalizeAfterPunctuation", "AutoNonVnRestore", "EnableDictionary"})
            check(!settingForClick(gone, false, old, key, value), std::string("a click on a former tray item changes nothing: ") + gone);

        using M = MenuMode;
        check(menuModes(old) == std::vector<MenuMode>{M::Sen, M::Preedit, M::Off, M::Teencode, M::Latex}, "the ` menu keeps its order and always has the typing modes");
        check(menuKey(old, IBUS_KEY_x, 0).kind == MenuKey::Pass && menuKey(old, IBUS_KEY_e, 0).mode == M::Off && menuKey(old, IBUS_KEY_1, 0).mode == M::Sen &&
                  menuKey(old, IBUS_KEY_q, 0).mode == M::Preedit && menuKey(old, IBUS_KEY_l, 0).mode == M::Latex,
              "the ` menu keys are fixed");
        const auto withVim = modeMenuItems(old, {true, false, false});
        check(std::any_of(withVim.begin(), withVim.end(), [](const MenuItem& item) { return item.mode == M::Vim && item.label == "Vim mode: on"; }),
              "an app with Vim mode on gets the Vim item while it is hidden, to turn it off");
        IBusSettings hidden     = defaultSettings();
        hidden.showModeVim      = false;
        hidden.showModeTeencode = false;
        hidden.showModeLatex    = false;
        check(menuModes(hidden) == std::vector<MenuMode>{M::Sen, M::Preedit, M::Off}, "hidden switches leave the ` menu");
        const auto allOn = modeMenuItems(hidden, {true, true, true});
        check(allOn.size() == 6 && allOn[3].mode == M::Teencode && allOn[4].mode == M::Vim && allOn[5].mode == M::Latex,
              "every switch an app has on is listed, in the fixed order");

        check(old.options.inputMethod == "VNI" && !old.options.freeMarking && !old.showModeVim && old.options.lockWordKey == LockWordKey::Alt,
              "an old file with removed keys keeps every other value");
        check(!old.options.backspaceRemovesTone, "Backspace always deletes the letter, whatever an old file says");
        const IniFile written = parseIni(settingsText(old));
        for (const char* dropped : DroppedNames)
            check(written.top.count(dropped) == 0, std::string(dropped) + " is no longer written");
        for (const char* kept : {"ModernStyle", "FreeMarking", "CapitalizeMacro", "RawWordAfterSlash", "LockWordModifier", "ShowModeVim", "DirectTyping"})
            check(written.top.count(kept) != 0, std::string(kept) + " is still written");

        // The engine edits single lines, so the removed ones stay where they are and none is added.
        SettingsPaths paths = pathsIn(root / "kept");
        write(paths.settingsFile(), std::string("InputMethod=VNI\n") + DroppedKeys);
        write(paths.importedMark(), "");
        write(paths.senDefaultMark(), "");
        check(prepareSettings(paths), "prepare a file with removed keys");
        const IniFile kept = parseIni(read(paths.settingsFile()));
        check(valueOf(kept, "ShortcutOff") == "x" && valueOf(kept, "ModeOrder") == "Off,Preedit,Sen,Latex,Vim,Teencode" && valueOf(kept, "InputMethod") == "VNI",
              "the removed lines stay in the file as they were");
        paths = pathsIn(root / "not-added");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        write(paths.senDefaultMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", std::string("SettingsVersion=7\n") + DroppedKeys);
        check(prepareSettings(paths), "update a file from before the removed keys");
        const IniFile updated = parseIni(read(paths.settingsFile()));
        for (const char* dropped : DroppedNames)
            check(updated.top.count(dropped) == 0, std::string(dropped) + " is not added to an older file");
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
        write(paths.fcitxConfigDir + "/ngosen-input-method-apps.conf", "[Apps]\n[Apps/0]\nApp=kate\nValue=VNI\n\n");
        write(paths.fcitxConfigDir + "/ngosen-charset-apps.conf", "[Apps]\n[Apps/0]\nApp=soffice\nValue=\"TCVN3 (ABC)\"\n\n");
        write(paths.fcitxConfigDir + "/ngosen-vim-apps.conf", "kitty\n");
        write(paths.fcitxConfigDir + "/ngosen-teencode-apps.conf", "discord\n");
        write(paths.fcitxConfigDir + "/ngosen-latex-apps.conf", "texstudio\n");
        write(paths.fcitxConfigDir + "/ngosen-web-terminal-apps.conf", "orca\n");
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
        check(read(paths.inputMethodAppsFile()) == "[Apps]\n[Apps/0]\nApp=kate\nValue=VNI\n\n", "the input method of each app copied as it is");
        check(read(paths.charsetAppsFile()) == "[Apps]\n[Apps/0]\nApp=soffice\nValue=\"TCVN3 (ABC)\"\n\n", "the charset of each app copied as it is");
        check(read(paths.vimAppsFile()) == "kitty\n", "the apps with Vim mode copied as they are");
        check(read(paths.teencodeAppsFile()) == "discord\n", "the apps with teencode copied as they are");
        check(read(paths.latexAppsFile()) == "texstudio\n", "the apps with LaTeX symbols copied as they are");
        check(read(paths.webTerminalAppsFile()) == "orca\n", "the apps with an xterm.js terminal copied as they are");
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

    void testMacroScopes(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        const std::string   saved = "[Macro/0]\nKey=ko\nValue=không\n\n[Macro/1]\nKey=>=\nValue=≥\n\n[Macro/2]\nKey=<=\nValue=≤\nScope=English\n\n"
                                    "[Macro/3]\nKey=a.b\nValue=\"a b\"\nScope=Both\n\n[Macro/4]\nKey=g.h\nValue=GitHub\n";
        write(paths.macroFile(), saved);
        check(prepareSettings(paths), "prepare a table saved before macros had scopes");
        const IniFile table  = parseIni(read(paths.macroFile()));
        const auto    macros = iniMacros(table);
        check(macros.size() == 5, "every macro is still there: " + std::to_string(macros.size()));
        if (macros.size() == 5) {
            check(macros[0].scope == MacroScope::Both, "a macro of letters keeps both typings");
            check(macros[1].scope == MacroScope::Vietnamese && macros[1].value == "≥", "a saved macro with symbols is limited to Vietnamese typing");
            check(macros[2].scope == MacroScope::English, "a scope the user picked stays");
            check(macros[3].scope == MacroScope::Vietnamese && macros[3].value == "a b", "a saved Both on a macro with symbols is limited too");
            check(macros[4].scope == MacroScope::Vietnamese && macros[4].key == "g.h", "the last macro is limited as well");
        }
        check(valueOf(table, "SymbolMacrosScoped") == "True", "the table is marked");

        const std::string again = "SymbolMacrosScoped=True\n[Macro/0]\nKey=->\nValue=→\n";
        write(paths.macroFile(), again);
        check(prepareSettings(paths) && read(paths.macroFile()) == again, "a macro with symbols added later keeps both typings");

        const std::string plain = "[Macro/0]\nKey=ko\nValue=không\n";
        write(paths.macroFile(), plain);
        check(prepareSettings(paths) && read(paths.macroFile()) == plain, "a table with no symbols is left as it is");

        std::string  viqr            = "[Macro/0]\nKey=a^\nValue=â\n[Macro/1]\nKey=>=\nValue=≥\n";
        IBusSettings settings        = defaultSettings();
        settings.options.inputMethod = "VIQR";
        check(limitSavedSymbolMacros(viqr, settings), "a VIQR table with >= changes");
        const auto held = iniMacros(parseIni(viqr));
        check(held.size() == 2 && held[0].scope == MacroScope::Both && held[1].scope == MacroScope::Vietnamese, "a key VIQR types as one word keeps both typings");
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
        check(valueOf(ini, "InputMethod") == "VNI", "the upgrade keeps the other settings");

        paths = upgraded("guessing-off", "GuessDiacritics=False\n");
        ini   = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "FixTypos") == "False", "Đoán dấu turned off before turns fixing off too");

        write(paths.settingsFile(), withSetting(read(paths.settingsFile()), "GuessDiacritics", "True"));
        check(prepareSettings(paths), "prepare after the upgrade");
        ini = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "True", "the upgrade runs once, so later choices stay");

        // One switch for sentences and lines became two.
        paths = upgraded("split-capitals", "FixTypos=True\nAutoCapitalizeAfterPunctuation=True\n");
        ini   = parseIni(read(paths.settingsFile()));
        check(valueOf(ini, "AutoCapitalizeAfterPunctuation") == "True" && valueOf(ini, "CapitalizeStartOfText") == "True", "whoever had capitals keeps both kinds");
        write(paths.settingsFile(), withSetting(read(paths.settingsFile()), "AutoCapitalizeAfterPunctuation", "False"));
        check(prepareSettings(paths) && valueOf(parseIni(read(paths.settingsFile())), "AutoCapitalizeAfterPunctuation") == "False" &&
                  valueOf(parseIni(read(paths.settingsFile())), "CapitalizeStartOfText") == "True",
              "sentence capitals turned off afterwards leave line capitals on");

        // fcitx5 upgrades its own file only when it runs; an older one imported here gets the same upgrade.
        const SettingsPaths oldFcitx = pathsIn(root / "old-fcitx5");
        write(oldFcitx.fcitxConfigDir + "/ngosen.conf",
              "SettingsVersion=2\nGuessDiacritics=False\nWordPhrases=Off\nAutoCapitalizeAfterPunctuation=False\nCapitalizeStartOfText=True\n");
        check(prepareSettings(oldFcitx), "import from an older fcitx5 edition");
        ini = parseIni(read(oldFcitx.settingsFile()));
        check(valueOf(ini, "FixTypos") == "False" && valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "AutoCapitalizeAfterPunctuation") == "False" &&
                  valueOf(ini, "CapitalizeStartOfText") == "True",
              "an older fcitx5 file is upgraded as fcitx5 would");
        const SettingsPaths newFcitx = pathsIn(root / "new-fcitx5");
        write(newFcitx.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=7\nGuessDiacritics=True\n");
        check(prepareSettings(newFcitx), "import from a current fcitx5 edition");
        ini = parseIni(read(newFcitx.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "True" && valueOf(ini, "FixTypos") == "True", "a current fcitx5 file is imported as it is");

        const SettingsPaths fresh = pathsIn(root / "fresh");
        check(prepareSettings(fresh), "a new install");
        ini = parseIni(read(fresh.settingsFile()));
        check(valueOf(ini, "GuessDiacritics") == "False" && valueOf(ini, "FixTypos") == "False", "a new install starts with fixing and Đoán dấu off");
        check(valueOf(ini, "AutoCapitalizeAfterPunctuation") == "False", "a new install leaves capitals off");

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
        check(valueOf(imported("caps-start", "SettingsVersion=5\nCapitalizeStartOfText=True\n"), "CapitalizeStartOfText") == "True", "line capitals from before the merge stay");
        check(valueOf(imported("caps-stale", "SettingsVersion=14\nCapitalizeStartOfText=True\n"), "CapitalizeStartOfText") == "False", "a value one switch had replaced is stale");
        check(valueOf(imported("caps-one", "SettingsVersion=14\nAutoCapitalizeAfterPunctuation=True\n"), "CapitalizeStartOfText") == "True", "one switch stood for lines too");
        check(valueOf(imported("caps-split", "SettingsVersion=15\nAutoCapitalizeAfterPunctuation=True\n"), "CapitalizeStartOfText") == "False",
              "line capitals off in fcitx5 stay off");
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
        write(paths.fcitxConfigDir + "/ngosen.conf", "ShowModeVim=False\nUiLanguage=English\n");
        check(prepareSettings(paths), "mode menu settings added after the import are carried over");
        const IBusSettings menu = readSettings(parseIni(read(paths.settingsFile())));
        check(!menu.showModeVim && menu.showModeLatex, "the switches hidden from the fcitx5 mode menu stay hidden");
        check(menu.uiLanguage == "English", "the interface language picked in fcitx5 comes over");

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
              "macros in English stay off in an earlier file without fcitx5 settings");

        // This edition has its own switch key, so an earlier file without one keeps Ctrl+Shift.
        paths = pathsIn(root / "toggle-key");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "ToggleKey=Shift+Alt_L Shift+Alt_R Alt+Shift_L Alt+Shift_R\n");
        check(prepareSettings(paths) && readSettings(parseIni(read(paths.settingsFile()))).toggleKeys == defaultToggleKeys(),
              "fcitx5's switch key does not replace this edition's");
    }

    // Each step of fcitx5's upgradeSettings() for a saved file, on both sides of its version.
    void testFcitxUpgradeSteps() {
        const auto upgraded = [](const std::string& version, const std::string& rest = "") {
            return upgradedFcitxSettings(parseIni((version.empty() ? "" : "SettingsVersion=" + version + "\n") + rest));
        };
        check(valueOf(upgraded("8"), "AutoCapitalizeAfterPunctuation") == "<missing>" && valueOf(upgraded("9"), "AutoCapitalizeAfterPunctuation") == "True" &&
                  valueOf(upgraded("10"), "AutoCapitalizeAfterPunctuation") == "<missing>",
              "version 9 alone keeps capitals on");
        check(valueOf(upgraded("1"), "ChatShorthand") == "<missing>" && valueOf(upgraded("2"), "ChatShorthand") == "True" && valueOf(upgraded("10"), "ChatShorthand") == "True" &&
                  valueOf(upgraded("11"), "ChatShorthand") == "<missing>",
              "versions 2 to 10 keep chat abbreviations on");
        for (const char* key : {"ShowModeTeencode", "ShowModeVim", "ShowModeLatex"})
            check(valueOf(upgraded("11"), key) == "True" && valueOf(upgraded("12"), key) == "<missing>", std::string("versions before 12 keep ") + key + " on");
        check(valueOf(upgraded("12"), "EnableMacroInOffMode") == "False" && valueOf(upgraded("13"), "EnableMacroInOffMode") == "<missing>",
              "versions before 13 keep macros in English off");
        check(valueOf(upgraded("13"), "FixTypos") == "True" && valueOf(upgraded("14"), "FixTypos") == "<missing>", "versions before 14 keep fixing on");
        check(valueOf(upgraded("4", "GuessDiacritics=False\n"), "FixTypos") == "False" && valueOf(upgraded("4", "GuessDiacritics=True\n"), "FixTypos") == "True",
              "Đoán dấu turned off before version 5 still turns fixing off");
        check(valueOf(upgraded("10", "ChatShorthand=False\nShowModeVim=False\nFixTypos=False\nEnableMacroInOffMode=True\n"), "ChatShorthand") == "False" &&
                  valueOf(upgraded("10", "ShowModeVim=False\n"), "ShowModeVim") == "False" && valueOf(upgraded("10", "FixTypos=False\n"), "FixTypos") == "False" &&
                  valueOf(upgraded("10", "EnableMacroInOffMode=True\n"), "EnableMacroInOffMode") == "True",
              "a value in the file is kept");
        const IniFile none = upgraded("");
        check(valueOf(none, "ChatShorthand") == "<missing>" && valueOf(none, "ShowModeVim") == "True" && valueOf(none, "FixTypos") == "True",
              "a file without SettingsVersion is version 0, as fcitx5 reads it");
        // fcitx5 leaves a default out of its file, and a missing key here would follow the sentence switch.
        check(upgraded("15").top.size() == 2 && valueOf(upgraded("15"), "CapitalizeStartOfText") == "False", "a current file only gets its line capitals spelled out");
    }

    // New installs get the new defaults; a file written before them keeps what it meant.
    void testNewDefaults(const fs::path& root) {
        const auto prepared = [&root](const char* dir, const char* settings, const char* fcitx) {
            const SettingsPaths paths = pathsIn(root / dir);
            if (settings != nullptr) {
                write(paths.settingsFile(), settings);
                write(paths.importedMark(), "");
            }
            if (fcitx != nullptr)
                write(paths.fcitxConfigDir + "/ngosen.conf", fcitx);
            check(prepareSettings(paths), std::string("prepare ") + dir);
            return readSettings(parseIni(read(paths.settingsFile())));
        };
        const auto allOff = [](const IBusSettings& s) { return !s.options.fixTypos && !s.options.chatShorthand && !s.showModeTeencode && !s.showModeVim && !s.showModeLatex; };
        const auto allOn  = [](const IBusSettings& s) { return s.options.fixTypos && s.options.chatShorthand && s.showModeTeencode && s.showModeVim && s.showModeLatex; };
        check(allOff(prepared("fresh", nullptr, nullptr)), "a new install has fixing, chat abbreviations and the hidden menu items off");
        check(allOn(prepared("earlier", "InputMethod=VNI\n", nullptr)), "a file from an earlier release keeps them on");
        IBusSettings chosen          = defaultSettings();
        chosen.options.fixTypos      = true;
        chosen.options.chatShorthand = true;
        chosen.showModeVim           = true;
        check(sameOptions(prepared("chosen-on", settingsText(chosen).c_str(), nullptr), chosen), "values in the file are kept");
        check(sameOptions(prepared("chosen-off", settingsText(defaultSettings()).c_str(), "SettingsVersion=10\n"), defaultSettings()), "values in the file are kept over fcitx5's");

        check(allOn(prepared("import-10", nullptr, "SettingsVersion=10\n")), "an fcitx5 file from version 10 keeps them on");
        check(allOff(prepared("import-14", nullptr, "SettingsVersion=14\n")), "a current fcitx5 file has the new defaults");
        check(!prepared("import-4", nullptr, "SettingsVersion=4\nGuessDiacritics=False\n").options.fixTypos, "Đoán dấu off in an old fcitx5 file turns fixing off");
        check(allOn(prepared("later-10", "InputMethod=VNI\n", "SettingsVersion=10\n")), "a key added later comes from a version 10 fcitx5 file upgraded");
        const IBusSettings later = prepared("later-14", "InputMethod=VNI\nFixTypos=True\n", "SettingsVersion=14\n");
        check(!later.options.chatShorthand && !later.showModeVim && later.options.fixTypos, "a key added later comes from a current fcitx5 file as it is");

        // Macros in English: on for new installs, off for a file or an fcitx5 version from before.
        check(prepared("macro-fresh", nullptr, nullptr).options.enableMacroInOffMode, "a new install expands macros in English");
        check(!prepared("macro-earlier", "InputMethod=VNI\n", nullptr).options.enableMacroInOffMode, "a file from an earlier release keeps macros in English off");
        check(!prepared("macro-import-12", nullptr, "SettingsVersion=12\n").options.enableMacroInOffMode, "an fcitx5 file from version 12 keeps macros in English off");
        check(prepared("macro-import-13", nullptr, "SettingsVersion=13\n").options.enableMacroInOffMode, "an fcitx5 file from version 13 expands macros in English");
        check(prepared("macro-import-14", nullptr, "SettingsVersion=14\n").options.enableMacroInOffMode, "a current fcitx5 file expands macros in English");
        check(!prepared("macro-later-12", "InputMethod=VNI\n", "SettingsVersion=12\n").options.enableMacroInOffMode,
              "macros in English added later come from a version 12 fcitx5 file upgraded");
        check(prepared("macro-later-14", "InputMethod=VNI\n", "SettingsVersion=14\n").options.enableMacroInOffMode,
              "macros in English added later come from a current fcitx5 file as it is");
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

    // Gõ ngắn: off for everyone until turned on, here or in fcitx5.
    void testShortTyping(const fs::path& root) {
        const auto value = [](const SettingsPaths& paths, const char* key) { return valueOf(parseIni(read(paths.settingsFile())), key); };
        const auto both  = [&value](const SettingsPaths& paths) { return value(paths, "ShortFinals") + " " + value(paths, "ShortOnsets"); };
        check(!defaultSettings().options.shortFinals && !defaultSettings().options.shortOnsets, "short typing is off by default, as in the core");
        const IBusSettings read = readSettings(parseIni("ShortFinals=True\nShortOnsets=True\n"));
        check(read.options.shortFinals && read.options.shortOnsets, "ShortFinals and ShortOnsets are read");
        IBusSettings on        = defaultSettings();
        on.options.shortFinals = true;
        check(readSettings(parseIni(settingsText(on))).options.shortFinals && !readSettings(parseIni(settingsText(on))).options.shortOnsets, "short typing round trip");

        SettingsPaths paths = pathsIn(root / "fresh");
        check(prepareSettings(paths) && both(paths) == "False False", "a new install writes short typing off");

        const auto earlier = [](const SettingsPaths& at, const char* settings) {
            write(at.settingsFile(), settings);
            write(at.importedMark(), "");
        };
        paths = pathsIn(root / "earlier");
        earlier(paths, "InputMethod=VNI\n");
        check(prepareSettings(paths) && both(paths) == "False False", "an earlier file gets short typing off");

        paths = pathsIn(root / "earlier-fcitx5");
        earlier(paths, "InputMethod=VNI\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nShortFinals=True\n");
        check(prepareSettings(paths) && both(paths) == "True False", "short typing turned on in fcitx5 comes over to an earlier file");

        paths = pathsIn(root / "chosen-here");
        earlier(paths, "ShortOnsets=False\n");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nShortOnsets=True\n");
        check(prepareSettings(paths) && value(paths, "ShortOnsets") == "False", "short typing chosen in this edition is kept over fcitx5's");

        paths = pathsIn(root / "import");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nShortOnsets=True\n");
        check(prepareSettings(paths) && both(paths) == "False True", "importing from fcitx5 keeps its short typing");
    }

    // Off for everyone until turned on, here or in fcitx5.
    void testPreferEnglish(const fs::path& root) {
        const auto saved = [](const SettingsPaths& paths) { return valueOf(parseIni(read(paths.settingsFile())), "PreferEnglish"); };
        check(!defaultSettings().options.preferEnglish, "the English word is not preferred by default");
        IBusSettings on          = defaultSettings();
        on.options.preferEnglish = true;
        check(readSettings(parseIni(settingsText(on))).options.preferEnglish, "PreferEnglish round trip");

        SettingsPaths paths = pathsIn(root / "earlier");
        write(paths.settingsFile(), "InputMethod=Telex\n");
        write(paths.importedMark(), "");
        check(prepareSettings(paths) && saved(paths) == "False", "an earlier file gets PreferEnglish off");

        paths = pathsIn(root / "earlier-fcitx5");
        write(paths.settingsFile(), "InputMethod=Telex\n");
        write(paths.importedMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=15\nPreferEnglish=True\n");
        check(prepareSettings(paths) && saved(paths) == "True", "PreferEnglish turned on in fcitx5 comes over to an earlier file");
    }

    // BiAn is typed by the core; the shell only names it and hands its settings over.
    void testBian(const fs::path& root) {
        const auto methods = inputMethodNames();
        check(methods.size() > 3 && methods[0] == "Telex" && methods[1] == "VNI" && methods[2] == "BiAn" && methods.back() == "Custom", "BiAn is listed after VNI");

        IBusSettings on            = defaultSettings();
        on.options.inputMethod     = "BiAn";
        on.options.bianLevel       = 3;
        on.options.bianHints       = BianHints::Always;
        on.options.bianHintShorter = false;
        on.options.bianMendTone    = false;
        on.options.bianWriteY      = true;
        const Options saw          = readSettings(parseIni(settingsText(on))).options;
        check(saw.inputMethod == "BiAn" && saw.bianLevel == 3 && saw.bianHints == BianHints::Always, "the BiAn level and hints round trip");
        check(!saw.bianHintShorter && !saw.bianMendTone && saw.bianWriteY, "the BiAn switches round trip");
        for (const char* level : {"0", "5", "12", "x", ""})
            check(readSettings(parseIni(std::string("BiAnLevel=") + level + "\n")).options.bianLevel == 1, "a level BiAn does not have is left out");
        check(readSettings(parseIni("BiAnHints=Off\n")).options.bianHints == BianHints::Off, "the hints are turned off by name");

        SettingsPaths paths = pathsIn(root / "earlier-fcitx5");
        write(paths.settingsFile(), "InputMethod=Telex\n");
        write(paths.importedMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=15\nBiAnLevel=2\nBiAnWriteY=True\n");
        check(prepareSettings(paths), "an earlier file is brought up to date");
        const auto saved = parseIni(read(paths.settingsFile()));
        check(valueOf(saved, "BiAnLevel") == "2" && valueOf(saved, "BiAnWriteY") == "True" && valueOf(saved, "BiAnHints") == "Pause",
              "the BiAn settings of fcitx5 come over to an earlier file");
    }

    // On for everyone, as in fcitx5, unless turned off here or there.
    void testFixMisspellings(const fs::path& root) {
        const auto saved = [](const SettingsPaths& paths) { return valueOf(parseIni(read(paths.settingsFile())), "FixMisspellings"); };
        check(defaultSettings().options.fixMisspellings, "misspellings are fixed by default");
        IBusSettings off            = defaultSettings();
        off.options.fixMisspellings = false;
        check(!readSettings(parseIni(settingsText(off))).options.fixMisspellings, "FixMisspellings round trip");

        SettingsPaths paths = pathsIn(root / "earlier");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        check(prepareSettings(paths) && saved(paths) == "True", "an earlier file gets misspellings fixed");

        paths = pathsIn(root / "earlier-fcitx5");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nFixMisspellings=False\n");
        check(prepareSettings(paths) && saved(paths) == "False", "fixing turned off in fcitx5 stays off in an earlier file");

        paths = pathsIn(root / "import");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nFixMisspellings=False\n");
        check(prepareSettings(paths) && saved(paths) == "False", "importing from fcitx5 keeps fixing turned off");
    }

    // On for everyone, as in fcitx5, unless turned off here or there.
    void testDropExtraKeys(const fs::path& root) {
        const auto saved = [](const SettingsPaths& paths) { return valueOf(parseIni(read(paths.settingsFile())), "DropExtraKeys"); };
        check(defaultSettings().options.dropExtraKeys, "extra keys are dropped by default");
        IBusSettings off          = defaultSettings();
        off.options.dropExtraKeys = false;
        check(!readSettings(parseIni(settingsText(off))).options.dropExtraKeys, "DropExtraKeys round trip");

        SettingsPaths paths = pathsIn(root / "earlier");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        check(prepareSettings(paths) && saved(paths) == "True", "an earlier file keeps dropping extra keys");

        paths = pathsIn(root / "earlier-fcitx5");
        write(paths.settingsFile(), "InputMethod=VNI\n");
        write(paths.importedMark(), "");
        write(paths.fcitxConfigDir + "/ngosen.conf", "SettingsVersion=14\nDropExtraKeys=False\n");
        check(prepareSettings(paths) && saved(paths) == "False", "keeping extra keys in fcitx5 comes over to an earlier file");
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
    testMacroScopes(root / "macro-scopes");
    testAnnounce(root / "announce");
    testKilledHalfway(root / "killed");
    testLaterSettingsCarriedOver(root / "later");
    testGuessingUpgrade(root / "guessing");
    testFcitxUpgradeSteps();
    testNewDefaults(root / "new-defaults");
    testSenDefault(root / "sen");
    testDuplicateLayout(root / "sources");
    testRemovedSettings(root / "removed");
    testMenuWithoutRemovedItems();
    testFixedMenus(root / "fixed");
    testShortTyping(root / "short");
    testPreferEnglish(root / "prefer-english");
    testBian(root / "bian");
    testFixMisspellings(root / "misspellings");
    testDropExtraKeys(root / "extra-keys");
    fs::remove_all(root);
    if (failures == 0)
        std::cout << "all settings checks passed\n";
    return failures == 0 ? 0 : 1;
}
