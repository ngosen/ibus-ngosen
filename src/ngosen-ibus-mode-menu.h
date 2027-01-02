/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "ngosen-engine-resources.h"
#include "ngosen-ibus-config.h"

#include <glib.h>
#include <optional>
#include <string>
#include <vector>

typedef struct _IBusLookupTable IBusLookupTable;

namespace ngosen {

    // The modes the menu offers, kept for the app in use. Vim, Teencode and Latex are no modes but switch Vim
    // mode, teencode and LaTeX symbols for the app, and Program Vietnamese for one terminal program, as in fcitx5.
    enum class MenuMode {
        Sen,
        Preedit,
        Off,
        Vim,
        Teencode,
        Latex,
        Program
    };

    struct MenuItem {
        MenuMode    mode;
        std::string label;
        guint       key = 0;
        // The mode the app types in now, which the menu marks; the cursor may move away from it.
        bool current = false;
    };

    // What the app in use has switched on, which the items of its switches say.
    struct MenuSwitches {
        bool vim      = false;
        bool teencode = false;
        bool latex    = false;
        // The terminal program the menu can switch; no item while it is not known.
        std::optional<EngineResources::ProgramTyped> program = std::nullopt;
    };

    // As in fcitx5, the typing modes, then the switches the settings show and those the app has on, each
    // on a fixed key.
    std::vector<MenuItem> modeMenuItems(const IBusSettings& settings, const MenuSwitches& switches = {});

    bool                  convertsSelection(const IBusSettings& settings, guint keyval, guint state);

    // inputMethod is the one the app types with, and keymap the custom keymap in use, if any.
    bool opensModeMenu(const IBusSettings& settings, const std::string& inputMethod, const std::vector<KeymapEntry>& keymap, guint keyval, guint state);

    // What a key pressed while the menu is open does.
    struct MenuKey {
        enum Kind {
            // Closes the menu and lets the key type as if the menu was never opened.
            Pass,
            Close,
            Up,
            Down,
            PickCursor,
            Pick,
            TypeMenuKey
        } kind        = Pass;
        MenuMode mode = MenuMode::Sen;
        // The key TypeMenuKey types, which is not the key pressed when an item took the menu key.
        guint typed = 0;
    };

    MenuKey          menuKey(const IBusSettings& settings, guint keyval, guint state, const MenuSwitches& switches = {});

    IBusLookupTable* newModeMenuTable(const std::vector<MenuItem>& items, guint cursor);

} // namespace ngosen
