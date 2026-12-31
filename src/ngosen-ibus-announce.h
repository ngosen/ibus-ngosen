/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include <functional>
#include <string>

namespace ngosen {

    // Opens the settings window on its What's new page.
    void openWhatsNew();

    // Tells an updated user what the release brought, with a button that runs open. Does nothing for
    // an empty release. The engine starts with the session, and a notice sent before the desktop is
    // up is lost, so it waits a few seconds.
    void announceRelease(const std::string& release, unsigned delaySeconds = 5, std::function<void()> open = openWhatsNew);

    // Opens the settings window on page, such as "guessing" or "macros".
    void openSettingsPage(const std::string& page);
    // The Per app page, on the app's row when it can have settings of its own.
    void openAppSettings(const std::string& app);
    void openSettingsWindow();

    // A desktop notice that goes away by itself, for when there is no field to show text next to.
    void notify(const std::string& title, const std::string& body = {});

    // A notice with a Show button that runs open; sent is told whether the desktop took it, so a notice
    // that never showed can be tried again in a later session.
    void announce(const std::string& title, const std::string& body, unsigned delaySeconds, std::function<void()> open, std::function<void(bool)> sent = {});

} // namespace ngosen
