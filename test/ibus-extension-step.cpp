// SPDX-License-Identifier: GPL-3.0-or-later
#include "ngosen-ibus-shell.h"

#include <iostream>
#include <string>

namespace {
    int failures = 0;

    using ngosen::ExtensionFacts;
    using ngosen::ExtensionStep;

    const char* name(ExtensionStep step) {
        switch (step) {
            case ExtensionStep::None: return "none";
            case ExtensionStep::Mark: return "mark";
            case ExtensionStep::Enable: return "enable";
        }
        return "?";
    }

    void expect(const std::string& what, const ExtensionFacts& facts, ExtensionStep want) {
        const ExtensionStep got = ngosen::extensionStep(facts);
        if (got == want)
            return;
        std::cerr << "FAIL: " << what << ": got " << name(got) << ", want " << name(want) << "\n";
        ++failures;
    }

    // An installed extension GNOME Shell knows, off, on Wayland, with nothing in GNOME's settings.
    ExtensionFacts off(const std::string& version) {
        ExtensionFacts facts;
        facts.mode      = ngosen::Mode::Sen;
        facts.read      = true;
        facts.known     = true;
        facts.version   = version;
        facts.wayland   = true;
        facts.listedOff = false;
        return facts;
    }

    template <typename Change>
    ExtensionFacts with(ExtensionFacts facts, Change change) {
        change(facts);
        return facts;
    }
} // namespace

int main() {
    for (const char* version : {"46.0", "49.2", "50.1", "50.4", "51.0"})
        expect(std::string("enabled once on GNOME ") + version, off(version), ExtensionStep::Enable);
    expect("Preedit enables it too", with(off("51.0"), [](auto& f) { f.mode = ngosen::Mode::Preedit; }), ExtensionStep::Enable);
    expect("English leaves it alone", with(off("51.0"), [](auto& f) { f.mode = ngosen::Mode::Off; }), ExtensionStep::None);
    expect("enabled before: left alone", with(off("51.0"), [](auto& f) { f.marked = true; }), ExtensionStep::None);
    expect("already on: marked", with(off("51.0"), [](auto& f) { f.active = true; }), ExtensionStep::Mark);
    expect("already on and marked: nothing", with(off("51.0"), [](auto& f) { f.active = f.marked = true; }), ExtensionStep::None);

    expect("turned off by the user: marked, not enabled", with(off("51.0"), [](auto& f) { f.listedOff = true; }), ExtensionStep::Mark);
    expect("turned off by the user on 50.1: marked, not enabled", with(off("50.1"), [](auto& f) { f.listedOff = true; }), ExtensionStep::Mark);
    expect("every extension turned off: left alone", with(off("51.0"), [](auto& f) { f.allUserOff = true; }), ExtensionStep::None);
    expect("every extension turned off on 50.1: left alone", with(off("50.1"), [](auto& f) { f.allUserOff = true; }), ExtensionStep::None);

    expect("installed since login: wait for the next", with(off("51.0"), [](auto& f) { f.known = false; }), ExtensionStep::None);
    expect("GNOME Shell not answered yet", with(off("51.0"), [](auto& f) { f.read = false; }), ExtensionStep::None);
    expect("older GNOME than the extension declares", off("45.3"), ExtensionStep::None);
    expect("newer GNOME than the extension declares", off("52.0"), ExtensionStep::None);
    expect("X11 GNOME 49", with(off("49.2"), [](auto& f) { f.wayland = false; }), ExtensionStep::None);
    expect("X11 GNOME 50.1 still loses keys", with(off("50.1"), [](auto& f) { f.wayland = false; }), ExtensionStep::Enable);

    expect("no GNOME settings to read on 51: left alone", with(off("51.0"), [](auto& f) { f.listedOff.reset(); }), ExtensionStep::None);
    expect("no GNOME settings to read on 50.1: keys would be lost", with(off("50.1"), [](auto& f) { f.listedOff.reset(); }), ExtensionStep::Enable);

    if (failures == 0)
        std::cout << "ibus_extension_step: all passed\n";
    return failures == 0 ? 0 : 1;
}
