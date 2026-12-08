/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include <functional>
#include <string>

namespace ngosen {

    // Starts following GNOME Shell on the session bus, once. Enables the forward-keys extension at
    // most once for this user, where it is needed: enabledMark records that, so an extension the user
    // turns off stays off.
    void watchShell(const std::string& enabledMark);

    // Whether keys an engine forwards reach apps through GNOME Shell. False until the Shell has
    // answered, so a field types with the preedit rather than lose a deletion.
    bool shellDeliversKeys();

    void setShellDeliversKeysForTest(bool delivers);

    // Whether the extension presses BackSpace for this engine, which X11 apps under Xwayland take
    // like typed keys.
    bool shellPressesKeys();

    // False when the Shell refused or did not answer; it is then not asked again until it reloads.
    bool shellPressBackSpace(int count);

    // An empty presser stands for a Shell without the extension.
    void setShellKeyPresserForTest(std::function<bool(int)> press);

    // The app GNOME Shell relays, named as the core knows it; empty when the Shell has not told.
    const std::string& shellFocusedApp();

    // XDG_SESSION_TYPE alone misses a daemon started by hand, which keeps only WAYLAND_DISPLAY.
    bool isWaylandSession();

} // namespace ngosen
