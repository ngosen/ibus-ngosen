/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include <cstdint>
#include "ngosen-mode.h"

#include <functional>
#include <optional>
#include <string>

namespace ngosen {

    // What the engine knows when it decides about the forward-keys extension.
    struct ExtensionFacts {
        Mode        mode   = Mode::Off;
        bool        marked = false; // enabled once before, by the engine or the user
        bool        read   = false; // GNOME Shell answered about the extension
        bool        known  = false; // GNOME Shell found it, which a new install waits for until login
        bool        active = false;
        std::string version;
        bool        wayland    = false;
        bool        allUserOff = false; // org.gnome.shell disable-user-extensions
        // Listed in org.gnome.shell disabled-extensions; empty without that schema.
        std::optional<bool> listedOff;
    };

    enum class ExtensionStep {
        None,
        Mark,   // remember the extension as handled, so it is never enabled again
        Enable, // enable it, then mark
    };

    // Enables the extension once where it runs; one the user turned off stays off.
    ExtensionStep extensionStep(const ExtensionFacts& facts);

    // Starts following GNOME Shell on the session bus, once. Enables the forward-keys extension at
    // most once for this user, where it is needed: enabledMark records that, so an extension the user
    // turns off stays off.
    void watchShell(const std::string& enabledMark);

    // Whether keys an engine forwards reach apps through GNOME Shell. False until the Shell has
    // answered, so a field types with the preedit rather than lose a deletion.
    bool shellDeliversKeys();

    void setShellDeliversKeysForTest(bool delivers);

    // The app GNOME Shell relays, named as the core knows it; empty when the Shell has not told.
    const std::string& shellFocusedApp();

    // Asks the forward-keys extension to tell of mouse presses for the next 30 s, at most once per 5 s,
    // on Wayland while it runs: a Wayland app tells no one of a click in it.
    void askShellForClicks();

    // Called in the main loop with the time of the extension's last reading that saw the buttons up.
    void setShellPressHandler(std::function<void(uint64_t upAtUs)> handler);

    // XDG_SESSION_TYPE alone misses a daemon started by hand, which keeps only WAYLAND_DISPLAY.
    bool isWaylandSession();

} // namespace ngosen
