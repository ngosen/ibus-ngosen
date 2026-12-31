/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "ngosen-ibus-config.h"
#include "ngosen-state.h"

#include <ibus.h>
#include <string>

namespace ngosen {

    // The six items of the fcitx5 edition's tray menu, the same for everyone, shown in the GNOME input source menu.
    // own: what the app in use has of its own, which the menu names beside the shared choices it changes.
    IBusPropList*         newSettingsMenu(const IBusSettings& settings, bool english = false, const TypingState::OwnTyping& own = {});

    constexpr const char* SettingsWindowItem = "Settings";
    constexpr const char* SaveTypingLogItem  = "SaveTypingLog";
    // GNOME Shell shows the symbol of the item with this key in the top bar, whatever its type, and
    // ibus-ui-gtk3 in the tray through icon_prop_key in ngosen.xml.
    constexpr const char* InputModeItem = "InputMode";

    // The ngosen.conf change a click on an item asks for; an on/off item flips its value in
    // settings. False when it changes nothing: a radio item being unchecked, or a name the menu
    // does not have.
    bool settingForClick(const std::string& name, bool checked, const IBusSettings& settings, std::string& key, std::string& value);

} // namespace ngosen
