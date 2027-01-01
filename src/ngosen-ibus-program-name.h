/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include <optional>
#include <string>
#include <vector>

namespace ngosen {

    // The name the core knows a GNOME app by, from the id GNOME gives it: a Flatpak app is named as it
    // would be outside Flatpak.
    std::string gnomeProgramName(const std::string& appId);

    // Whether an app is this edition's settings window, by its own id or the desktop file GNOME names it by.
    bool isSettingsWindow(std::string program);
    // Whether the Per app page can list the app, by the name its settings are kept under.
    bool canHaveOwnSettings(const std::string& app);

    // As fcitx5 finds and reads desktop files, so both editions name an app alike.
    std::vector<std::string>   desktopFiles(const std::string& appId);
    std::optional<std::string> readStartupWmClass(const std::string& path);

    // The name the desktop shows for an app the engine knows by its program name, found by desktop file
    // id or StartupWMClass; the program name itself when no desktop file names it.
    std::string appDisplayName(const std::string& program);

} // namespace ngosen
