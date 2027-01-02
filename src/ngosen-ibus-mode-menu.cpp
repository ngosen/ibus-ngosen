/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-mode-menu.h"
#include "ngosen-ibus-i18n.h"

#include "ngosen-ibus-keys.h"

#include <ibus.h>
#include <string_view>

namespace ngosen {

    namespace {

        constexpr guint CommandModifiers = IBUS_CONTROL_MASK | IBUS_MOD1_MASK | IBUS_MOD4_MASK | IBUS_SUPER_MASK | IBUS_META_MASK;

        bool            matchesAny(const std::vector<std::string>& keys, guint keyval, guint state) {
            for (const auto& key : keys) {
                if (const auto chord = parseMenuKey(key); chord && matchesKey(*chord, keyval, state))
                    return true;
            }
            return false;
        }

        // VIQR puts tones on ` and ~, so a menu on those keys would take them from every word.
        bool typesWithKey(const std::string& inputMethod, const std::vector<KeymapEntry>& keymap, guint keyval) {
            const gunichar ch = ibus_keyval_to_unicode(keyval);
            if (ch == 0 || ch > 0x7f)
                return false;
            const std::string text(1, static_cast<char>(ch));
            if (inputMethod.find("VIQR") != std::string::npos && std::string_view("0'`?~.^+*(d").find(text) != std::string_view::npos)
                return true;
            for (const auto& entry : keymap) {
                if (entry.key == text)
                    return true;
            }
            return false;
        }

        // Every item's key, hidden ones too, so the key that types the menu key does not depend on the app.
        bool isItemKey(guint key) {
            switch (key) {
                case IBUS_KEY_1:
                case IBUS_KEY_q:
                case IBUS_KEY_e:
                case IBUS_KEY_t:
                case IBUS_KEY_v:
                case IBUS_KEY_l:
                case IBUS_KEY_p: return true;
                default: return false;
            }
        }

        std::string programLabel(const EngineResources::ProgramTyped& program) {
            std::string label = program.english ? _("Type Vietnamese in {} again") : _("Turn off Vietnamese in {}");
            if (const size_t at = label.find("{}"); at != std::string::npos)
                label.replace(at, 2, program.name);
            return label;
        }

        // The menu key when it is one key without modifiers, which is the only kind a press can type.
        guint plainMenuKey(const IBusSettings& settings) {
            if (settings.modeMenuKeys.size() != 1)
                return 0;
            const guint key = ibus_keyval_from_name(settings.modeMenuKeys[0].c_str());
            return key == IBUS_KEY_VoidSymbol ? 0 : ibus_keyval_to_lower(key);
        }

    } // namespace

    std::vector<MenuItem> modeMenuItems(const IBusSettings& settings, const MenuSwitches& on) {
        std::vector<MenuItem> items = {
            {MenuMode::Sen, _("Sen"), IBUS_KEY_1},
            {MenuMode::Preedit, _("Preedit"), IBUS_KEY_q},
            {MenuMode::Off, _("OFF"), IBUS_KEY_e},
        };
        // A switch that is on is listed even when hidden, since the menu is how to turn it off.
        // Teencode only changes which words go back to their keys, so it needs that setting on.
        if (settings.options.autoNonVnRestore && (settings.showModeTeencode || on.teencode))
            items.push_back({MenuMode::Teencode, on.teencode ? _("Teencode: on") : _("Teencode: off"), IBUS_KEY_t});
        if (settings.showModeVim || on.vim)
            items.push_back({MenuMode::Vim, on.vim ? _("Vim mode: on") : _("Vim mode: off"), IBUS_KEY_v});
        if (settings.showModeLatex || on.latex)
            items.push_back({MenuMode::Latex, on.latex ? _("LaTeX symbols: on") : _("LaTeX symbols: off"), IBUS_KEY_l});
        if (on.program)
            items.push_back({MenuMode::Program, programLabel(*on.program), IBUS_KEY_p});
        return items;
    }

    bool convertsSelection(const IBusSettings& settings, guint keyval, guint state) {
        return (state & IBUS_RELEASE_MASK) == 0 && matchesAny(settings.convertKeys, keyval, state);
    }

    bool opensModeMenu(const IBusSettings& settings, const std::string& inputMethod, const std::vector<KeymapEntry>& keymap, guint keyval, guint state) {
        return (state & IBUS_RELEASE_MASK) == 0 && matchesAny(settings.modeMenuKeys, keyval, state) && !typesWithKey(inputMethod, keymap, keyval);
    }

    MenuKey menuKey(const IBusSettings& settings, guint keyval, guint state, const MenuSwitches& switches) {
        switch (keyval) {
            case IBUS_KEY_Escape: return {MenuKey::Close};
            case IBUS_KEY_Up:
            case IBUS_KEY_ISO_Left_Tab: return {MenuKey::Up};
            case IBUS_KEY_Down:
            case IBUS_KEY_Tab: return {MenuKey::Down};
            case IBUS_KEY_space:
            case IBUS_KEY_Return:
            case IBUS_KEY_KP_Enter: return {MenuKey::PickCursor};
            default: break;
        }
        if ((state & CommandModifiers) == 0) {
            for (const auto& item : modeMenuItems(settings, switches)) {
                if (ibus_keyval_to_lower(keyval) == item.key)
                    return {MenuKey::Pick, item.mode};
            }
            // As in the fcitx5 edition: a menu key an item takes is typed with f instead.
            if (const guint menuKey = plainMenuKey(settings); keyval == IBUS_KEY_f && isItemKey(menuKey))
                return {MenuKey::TypeMenuKey, MenuMode::Sen, menuKey};
        }
        // As in the fcitx5 edition: the menu key again types itself, since ` is common in code.
        if (matchesAny(settings.modeMenuKeys, keyval, state))
            return {MenuKey::TypeMenuKey};
        return {MenuKey::Pass};
    }

    IBusLookupTable* newModeMenuTable(const std::vector<MenuItem>& items, guint cursor) {
        IBusLookupTable* table = ibus_lookup_table_new(static_cast<guint>(items.size()), cursor, TRUE, TRUE);
        ibus_lookup_table_set_orientation(table, IBUS_ORIENTATION_VERTICAL);
        for (guint i = 0; i < items.size(); ++i) {
            const std::string text = items[i].current ? items[i].label + "  \u2713" : items[i].label;
            ibus_lookup_table_append_candidate(table, ibus_text_new_from_string(text.c_str()));
            gchar* label = g_strdup_printf("%s.", ibus_keyval_name(items[i].key));
            ibus_lookup_table_set_label(table, i, ibus_text_new_from_string(label));
            g_free(label);
        }
        return table;
    }

} // namespace ngosen
