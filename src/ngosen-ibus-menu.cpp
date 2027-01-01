/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-menu.h"
#include "ngosen-ibus-i18n.h"

#include <algorithm>
#include <iterator>
#include <vector>

namespace ngosen {

    namespace {

        struct Toggle {
            const char* key;
            const char* label;
            bool (*isOn)(const IBusSettings&);
        };

        const Toggle        Macro = {"EnableMacro", N_("Macro"), [](const IBusSettings& s) { return s.options.enableMacro; }};

        const Toggle* const Toggles[] = {&Macro};

        // The two methods most people switch between, as in the fcitx5 edition; the rest stay in
        // the settings window.
        const std::vector<std::string> MenuInputMethods = {"Telex", "VNI", "BiAn"};

        IBusProperty*                  newItem(const std::string& key, IBusPropType type, const char* label, bool checked = false, IBusPropList* items = nullptr) {
            return ibus_property_new(key.c_str(), type, ibus_text_new_from_string(label), nullptr, nullptr, TRUE, TRUE, checked ? PROP_STATE_CHECKED : PROP_STATE_UNCHECKED, items);
        }

        // A plain item marked like the fcitx5 tray menu: GNOME Shell closes its menu on some switch
        // clicks and not others, but always on a plain item.
        IBusProperty* newMarkedItem(const std::string& key, const char* label, bool on) {
            const std::string marked = std::string(on ? "✔ " : "✖ ") + label;
            return newItem(key, PROP_TYPE_NORMAL, marked.c_str(), on);
        }

        IBusProperty* newToggle(const Toggle& toggle, const IBusSettings& settings) {
            return newMarkedItem(toggle.key, _(toggle.label), toggle.isOn(settings));
        }

        IBusProperty* newChoice(const std::string& key, const std::string& label, const std::vector<std::string>& names, const std::string& current) {
            IBusPropList* items = ibus_prop_list_new();
            for (const auto& name : names)
                ibus_prop_list_append(items, newItem(key + '/' + name, PROP_TYPE_RADIO, name.c_str(), name == current));
            return newItem(key, PROP_TYPE_MENU, label.c_str(), false, items);
        }

        std::string withOwn(const char* label, const std::string& own, const std::string& shared) {
            if (own.empty() || own == shared)
                return label;
            std::string note = _("{} in this app");
            if (const size_t at = note.find("{}"); at != std::string::npos)
                note.replace(at, 2, own);
            return std::string(label) + " (" + note + ")";
        }

        bool contains(const std::vector<std::string>& list, const std::string& value) {
            return std::find(list.begin(), list.end(), value) != list.end();
        }

    } // namespace

    IBusPropList* newSettingsMenu(const IBusSettings& settings, bool english, const TypingState::OwnTyping& own, bool appNamed) {
        IBusPropList* menu      = ibus_prop_list_new();
        IBusProperty* inputMode = newMarkedItem(InputModeItem, _("Vietnamese"), !english);
        // The top bar shows only text, so a dot stands for the fcitx5 edition's orange dot: text typed in an
        // old charset would come out garbled where Unicode is expected.
        const Options&     shared  = settings.options;
        const std::string& charset = own.outputCharset.empty() ? shared.outputCharset : own.outputCharset;
        const bool         legacy  = charset != "Unicode" && charset != "Unicode tổ hợp";
        ibus_property_set_symbol(inputMode, ibus_text_new_from_static_string(english ? "E" : legacy ? "V•" : "V"));
        ibus_prop_list_append(menu, inputMode);
        ibus_prop_list_append(menu, newChoice("InputMethod", withOwn(_("Input Method"), own.inputMethod, shared.inputMethod), MenuInputMethods, shared.inputMethod));
        ibus_prop_list_append(menu, newChoice("OutputCharset", withOwn(_("Charset"), own.outputCharset, shared.outputCharset), charsetNames(), shared.outputCharset));
        ibus_prop_list_append(menu, newToggle(Macro, settings));
        ibus_prop_list_append(menu, newItem(SaveTypingLogItem, PROP_TYPE_NORMAL, _("Save typing log")));
        IBusProperty* appSettings = newItem(AppSettingsItem, PROP_TYPE_NORMAL, _("Settings for this app…"));
        ibus_property_set_visible(appSettings, appNamed);
        ibus_prop_list_append(menu, appSettings);
        ibus_prop_list_append(menu, newItem(SettingsWindowItem, PROP_TYPE_NORMAL, _("Settings")));
        return menu;
    }

    bool settingForClick(const std::string& name, bool checked, const IBusSettings& settings, std::string& key, std::string& value) {
        if (const auto slash = name.find('/'); slash != std::string::npos) {
            key   = name.substr(0, slash);
            value = name.substr(slash + 1);
            if (key == "InputMethod")
                return checked && contains(MenuInputMethods, value);
            return key == "OutputCharset" && checked && contains(charsetNames(), value);
        }
        const auto toggle = std::find_if(std::begin(Toggles), std::end(Toggles), [&name](const Toggle* t) { return name == t->key; });
        if (toggle == std::end(Toggles))
            return false;
        // The panel sends the state it last showed for a plain item, which may be stale.
        key   = name;
        value = (*toggle)->isOn(settings) ? "False" : "True";
        return true;
    }

} // namespace ngosen
