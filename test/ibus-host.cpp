/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-host.h"
#include "ngosen-ibus-resources.h"
#include "ngosen-ibus-shell.h"
#include "ngosen-app-quirks.h"
#include "ngosen-xtest.h"
#include "ngosen-clock.h"

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using namespace ngosen;

namespace {

    SettingsPaths pathsIn(const fs::path& root) {
        return {root / "config/ngosen", root / "data/ngosen", root / "config/fcitx5/conf", root / "data/fcitx5/ngosen"};
    }

    int  failures = 0;

    void check(bool ok, const std::string& what) {
        if (!ok) {
            ++failures;
            std::cout << "FAIL " << what << '\n';
        }
    }

    // On an X11 session the core asks for real key presses, as fcitx5 gives it.
    void testXTest() {
        IBusEngine       engine{};
        IBusHost         host(&engine);
        std::vector<int> sent;
        setXTestSenderForTest([&sent](int count) {
            sent.push_back(count);
            return true;
        });
        check(host.pressSystemKeys(3) && sent == std::vector<int>{3}, "XTEST presses the backspaces");
        check(host.pressSystemKeys(-2) && sent == std::vector<int>{3, -2}, "XTEST selects with Shift+Left");
        setXTestSenderForTest({});
    }

    // Under Xwayland only apps the core marks as taking sent key events get them.
    void testXSend() {
        IBusEngine       engine{};
        IBusHost         host(&engine);
        std::vector<int> sent;
        setXSendSenderForTest([&sent](int count) {
            sent.push_back(count);
            return true;
        });
        host.setClient("qt5-im:wps");
        check(host.pressSystemKeys(3) && sent == std::vector<int>{3}, "an app that takes sent keys gets them under Xwayland");
        sent.clear();
        // Qt's IBus module names every app QIBusInputContext; the focused X window tells WPS 12 apart.
        std::string windowClass = "wpsoffice";
        setXFocusedClassForTest([&windowClass] { return windowClass; });
        host.setClient("QIBusInputContext");
        check(host.pressSystemKeys(3) && sent == std::vector<int>{3}, "WPS 12 over Qt's IBus module gets sent keys");
        sent.clear();
        windowClass = "telegram-desktop";
        host.setClient("QIBusInputContext");
        check(!host.pressSystemKeys(3) && sent.empty(), "other Qt apps get no sent keys");
        // ibus-x11 names every XIM client "xim"; Wine's window class is the .exe, Proton's the Steam app or its own name.
        for (const char* wine : {"notepad.exe", "GAME.EXE", "steam_app_489830", "steam_proton"}) {
            windowClass = wine;
            host.setClient("xim");
            check(host.pressSystemKeys(3) && sent == std::vector<int>{3}, "Wine over XIM gets sent keys");
            check(!forwardsBackspaces(host.field()), "Wine over XIM gets no forwarded backspaces");
            sent.clear();
        }
        for (const char* other : {"xterm", "emacs", "steam", ".exe", ""}) {
            windowClass = other;
            host.setClient("xim");
            check(host.field().program == "xim", "other XIM clients keep the name ibus-x11 gives");
            check(!host.pressSystemKeys(3) && sent.empty(), "other XIM clients get no sent keys");
        }
        setXFocusedClassForTest({});
        host.setClient("gtk3-im:gedit");
        check(!host.pressSystemKeys(3) && sent.empty(), "other apps under Xwayland get no sent keys");
        setXSendSenderForTest({});
    }

    // ibus-x11 1.5.32 to 1.5.34 drops some letters committed alone (ibus/ibus#2896).
    void testSteamKeepsItsLetters() {
        check(ibusMicroVersion("/usr/lib/x86_64-linux-gnu/libibus-1.0.so.5.0.534") == 34, "the library's file name gives its version");
        check(ibusMicroVersion("/usr/lib/libibus-1.0.so.5") == 0 && ibusMicroVersion("") == 0, "a name without the version gives none");
        IBusEngine  engine{};
        IBusHost    host(&engine);
        std::string windowClass;
        setXFocusedClassForTest([&windowClass] { return windowClass; });
        const auto loses = [&](int version, const char* window, const char* client = "xim") {
            setIBusMicroVersionForTest(version);
            windowClass = window;
            host.setClient(client);
            return host.losesLetters();
        };
        for (const char* steam : {"steam", "steamwebhelper"}) {
            check(loses(32, steam) && loses(34, steam), "Steam loses letters while ibus-x11 drops them");
            check(!loses(31, steam) && !loses(35, steam) && !loses(0, steam), "Steam keeps its letters with any other IBus");
        }
        for (const char* other : {"xterm", "steam_app_489830", "steam_proton", ""})
            check(!loses(34, other), "other X11 apps are left as they are");
        check(!loses(34, "steam", "gtk3-im:steam"), "only what ibus-x11 relays is affected");
        setXFocusedClassForTest({});
        setIBusMicroVersionForTest(-1);
    }

    // Minecraft drops the time 0 of keys forwarded through ibus-x11, on X11 and Xwayland alike.
    void testTimedKeys() {
        struct Sent {
            int  code;
            int  state;
            bool release;
        };
        IBusEngine        engine{};
        IBusHost          host(&engine);
        std::vector<Sent> sent;
        setXTimedSenderForTest([&sent](int code, int state, bool release) {
            sent.push_back({code, state, release});
            return true;
        });
        setXFocusedClassForTest([] { return "Minecraft* 1.21.4"; });
        host.setClient("xim");
        check(host.field().newerKeysOnly && host.field().program == "xim", "Minecraft keeps the name its typing mode is stored under");
        host.forwardKey(EditKey::BackSpace, false, 0);
        host.forwardKey(EditKey::BackSpace, true, 0);
        check(sent.size() == 2 && sent[0].code == 22 && !sent[0].release && sent[1].release, "Minecraft gets backspaces sent to its window");
        sent.clear();
        check(host.sentByUs(IBUS_KEY_BackSpace, XSentKeyState | IBUS_RELEASE_MASK), "our backspace is told apart when it comes back");
        check(!host.sentByUs(IBUS_KEY_BackSpace, 0) && !host.sentByUs(IBUS_KEY_Return, XSentKeyState), "typed keys are not taken for ours");
        setXFocusedClassForTest([] { return "xterm"; });
        host.setClient("xim");
        check(!host.sentByUs(IBUS_KEY_BackSpace, XSentKeyState), "other XIM clients get no sent keys");
        setXFocusedClassForTest({});
        setXTimedSenderForTest({});
    }

    // GNOME 50.0 to 50.3 drop forwarded keys whatever the typing mode, so with the underline an edit of
    // committed text goes through the text the Shell reports, and a terminal erases with DEL.
    void testShellFields() {
        IBusEngine engine{};
        engine.client_capabilities = IBUS_CAP_PREEDIT_TEXT | IBUS_CAP_SURROUNDING_TEXT;
        IBusHost host(&engine);
        host.setDirectTyping(false);
        host.setClient("gnome-shell");
        host.setReportedText("xin chao", 8, 8);
        setShellDeliversKeysForTest(false);
        check(host.field().sendsNoKeys && host.field().surroundingText, "preedit mode through a GNOME Shell that drops keys deletes through the text");
        check(host.surrounding().text() == "xin chao", "preedit mode through GNOME Shell reads the text the Shell reported");
        host.setContentType(IBUS_INPUT_PURPOSE_TERMINAL, IBUS_INPUT_HINT_NONE);
        check(host.field().sendsNoKeys && !host.field().surroundingText, "a terminal through a GNOME Shell that drops keys erases with DEL");
        host.setContentType(IBUS_INPUT_PURPOSE_FREE_FORM, IBUS_INPUT_HINT_NONE);
        setShellDeliversKeysForTest(true);
        check(!host.field().sendsNoKeys && host.field().surroundingText, "preedit mode through a GNOME Shell that delivers keys forwards them");
        setShellDeliversKeysForTest(false);
        host.setClient("gtk3-im:gedit");
        check(!host.field().sendsNoKeys, "another client in preedit mode still forwards keys");
    }

    // As in the fcitx5 edition, an address bar types straight in and the core guards its completion.
    void testShellAddressBar() {
        IBusEngine engine{};
        engine.client_capabilities = IBUS_CAP_PREEDIT_TEXT | IBUS_CAP_SURROUNDING_TEXT;
        IBusHost host(&engine);
        host.setDirectTyping(true);
        host.setClient("gnome-shell");
        host.setReportedText("xin", 3, 3);
        host.setContentType(IBUS_INPUT_PURPOSE_URL, IBUS_INPUT_HINT_NONE);
        setShellDeliversKeysForTest(true);
        check(host.field().url && !host.field().sendsNoKeys && host.field().surroundingText, "Sen in an address bar through GNOME Shell forwards keys");
        check(host.field().relayedByShell, "the core knows GNOME Shell passes the edits on");
        setShellDeliversKeysForTest(false);
        check(host.field().sendsNoKeys && host.field().preeditFallback, "an address bar through a GNOME Shell that drops keys keeps the preedit");
    }

    // The Shell names the focused app a moment after the focus moves, so the name counts only after a delay.
    void testAppNameAfterFocus() {
        IBusEngine engine{};
        IBusHost   host(&engine);
        host.setClient("gnome-shell");
        fakeClockUs = 1000000;
        host.setFocus(true);
        check(!host.field().appNameCurrent, "the app name is not current right after focus-in");
        fakeClockUs += 40000;
        check(!host.field().appNameCurrent, "nor 40 ms later");
        fakeClockUs += 20000;
        check(host.field().appNameCurrent, "60 ms after focus-in the app name is current");
        host.setFocus(false);
        check(!host.field().appNameCurrent, "a field without focus has no current app name");
        host.setFocus(true);
        check(!host.field().appNameCurrent, "the next focus-in starts the delay over");
        fakeClockUs = 0;
    }

    // Retyping after a switch replaces text before the cursor, so it needs to know when a click moved it.
    void testCursorMoves() {
        IBusEngine engine{};
        engine.client_capabilities = IBUS_CAP_PREEDIT_TEXT | IBUS_CAP_SURROUNDING_TEXT;
        IBusHost host(&engine);
        host.setClient("gnome-shell");
        check(host.seesCursorMoves(), "apps GNOME Shell relays reset on a click");
        host.setDirectTyping(true);
        check(host.seesCursorMoves(), "and so do they when typing straight in");
        host.setClient("xim");
        check(!host.seesCursorMoves(), "an XIM client never resets on a click");
        clicksWatched.store(true);
        check(host.seesCursorMoves(), "clicks the engine watches itself count for every app");
        clicksWatched.store(false);
    }

    // A backspace forwarded inside an XIM request comes back late; the core holds it for XIM fields.
    // ibus-x11 drops a DEL in a commit, so the field carries no app name that would pick that.
    void testXimField() {
        IBusEngine engine{};
        IBusHost   host(&engine);
        host.setDirectTyping(true);
        host.setClient("xim");
        const Field f = host.field();
        check(f.frontend == "xim" && f.program == "xim", "an XIM client is reported with the XIM frontend");
        check(!erasesWithCommittedDel(f), "an XIM client never erases with DEL");
        host.setClient("gtk3-im:gedit");
        check(host.field().frontend == "ibus" && host.field().program == "gtk3-im:gedit", "other clients stay IBus clients");
        check(!host.field().relayedByShell, "an IBus client of its own is not relayed by GNOME Shell");
        check(!host.field().macroTextBox, "a text editor is no place where macros are written");
        host.setClient("gtk4-im:io.github.ngosen.IBusNgoSen");
        check(host.field().macroTextBox, "the settings window is where macros are written");
    }

    // LibreOffice's X11 interface keeps one of several forwarded backspaces, but takes keys GNOME Shell presses.
    void testShellPressesKeys() {
        IBusEngine engine{};
        IBusHost   host(&engine);
        host.setDirectTyping(true);
        std::vector<int> pressed;
        setShellKeyPresserForTest([&pressed](int count) {
            pressed.push_back(count);
            return true;
        });
        host.setClient("xim");
        check(host.field().shellPressesKeys && !forwardsBackspaces(host.field()), "an XIM client gets the backspaces GNOME Shell presses");
        check(host.pressSystemKeys(3) && pressed == std::vector<int>{3}, "GNOME Shell presses them");
        host.setClient("gtk3-im:gedit");
        check(!host.field().shellPressesKeys, "an IBus client keeps forwarding");
        setShellKeyPresserForTest([](int) { return false; });
        host.setClient("xim");
        check(!host.pressSystemKeys(3) && !host.field().shellPressesKeys, "after a refused press the backspaces are forwarded again");
        setShellKeyPresserForTest({});
        check(!host.field().shellPressesKeys && !host.pressSystemKeys(3), "without the extension nothing is pressed");
    }

    bool samePage(const std::optional<CandidatePage>& page, int pageNumber, int cursor, bool hasPrev, bool hasNext) {
        return page && page->total == 10 && page->pageSize == 4 && page->page == pageNumber && page->cursor == cursor && page->hasPrev == hasPrev && page->hasNext == hasNext;
    }

    // The core pages and picks through the host, as with the fcitx5 candidate list.
    void testCandidates() {
        IBusEngine          engine{};
        IBusHost            host(&engine);
        std::vector<size_t> picked;
        host.showCandidates({"0", "1", "2", "3", "4", "5", "6", "7", "8", "9"}, 4, [&picked](size_t index) { picked.push_back(index); });
        check(samePage(host.candidates(), 0, 0, false, true), "a shown list starts on its first page with the first highlighted");
        host.prevCandidatePage();
        check(samePage(host.candidates(), 0, 0, false, true), "the page before the first is the first");
        host.nextCandidatePage();
        check(samePage(host.candidates(), 1, 4, true, true), "the next page highlights its first candidate");
        host.highlightCandidate(9);
        check(samePage(host.candidates(), 2, 9, true, false), "the last candidate is on the last page");
        host.pickCandidate(7);
        check(picked == std::vector<size_t>{7}, "a pick calls back with the index picked");

        picked.clear();
        host.showCandidates({"a", "b"}, 1, [&](size_t index) {
            picked.push_back(index);
            host.hideCandidates();
        });
        host.pickCandidate(1);
        check(picked == std::vector<size_t>{1} && !host.candidates(), "a pick that hides the list calls back once");

        picked.clear();
        host.showCandidates({"a"}, 1, [&picked](size_t index) { picked.push_back(index); });
        host.resetPanel();
        check(!host.candidates(), "resetPanel hides the list");
        host.pickCandidate(0);
        check(picked.empty(), "a pick after resetPanel calls nothing");

        host.showCandidates(std::vector<std::string>(20, "a"), 20, {});
        check(host.candidates() && host.candidates()->pageSize == 16, "a page is at most the 16 IBus can show");
    }

    // The panel on KDE Plasma numbers candidates with a blank label, so the core's numbers travel as labels.
    void testCandidateNumbers() {
        using Split = std::vector<std::pair<std::string, std::string>>;
        check(splitCandidateNumbers({"1.😂", "2.🤣"}) == Split{{"1.", "😂"}, {"2.", "🤣"}}, "a row's numbers become the labels");
        check(splitCandidateNumbers({"1. 😂", "2. 🤣"}) == Split{{"1.", "😂"}, {"2.", "🤣"}}, "a column's numbers and their space too");
        check(splitCandidateNumbers({"1.#️⃣", "2.0️⃣"}) == Split{{"1.", "#️⃣"}, {"2.", "0️⃣"}}, "an emoji that starts with a digit keeps it");
        check(splitCandidateNumbers({"Tab: 😂 🤣"}) == Split{{"", "Tab: 😂 🤣"}}, "text without a number keeps no label");
        check(splitCandidateNumbers({"2. xin chaof → 2. xin chào"}) == Split{{"", "2. xin chaof → 2. xin chào"}}, "a number the user typed is not a label");
        check(splitCandidateNumbers({"1.5 xin chaof → 1.5 xin chào"}) == Split{{"", "1.5 xin chaof → 1.5 xin chào"}}, "a typed number that reads like the first label is not one");
        check(splitCandidateNumbers({"1.a", "3.b"}) == Split{{"", "1.a"}, {"", "3.b"}}, "nor are numbers out of order");
    }

    void testWaylandSession() {
        const auto session = [](const char* type, const char* display) {
            type != nullptr ? setenv("XDG_SESSION_TYPE", type, 1) : unsetenv("XDG_SESSION_TYPE");
            display != nullptr ? setenv("WAYLAND_DISPLAY", display, 1) : unsetenv("WAYLAND_DISPLAY");
            return isWaylandSession();
        };
        check(session("wayland", nullptr), "a Wayland session");
        check(session(nullptr, "wayland-0"), "a daemon started by hand on Wayland");
        check(session("", "wayland-0"), "an empty session type");
        check(!session("x11", "wayland-0"), "a leftover WAYLAND_DISPLAY on X11");
        check(!session(nullptr, nullptr), "no session");
        unsetenv("XDG_SESSION_TYPE");
        unsetenv("WAYLAND_DISPLAY");
    }

    // Where the engine hears of every press, so the core may go by the words it remembers.
    void testSeesClicks(const fs::path& root) {
        IBusEngine    engine{};
        IBusHost      host(&engine);
        IBusResources resources(pathsIn(root));
        const auto    sees = [&](const char* client, const char* session, bool told) {
            setenv("XDG_SESSION_TYPE", session, 1);
            x11PressesTold = told;
            host.setClient(client);
            return resources.seesClicksIn(host.field());
        };
        check(sees("gnome-shell", "wayland", false), "GNOME Shell resets the field at a click");
        check(sees("gtk3-im:sublime_text", "x11", true), "an app on X11");
        check(!sees("gtk3-im:sublime_text", "x11", false), "an app on X11 once a tap went untold");
        check(sees("xim", "wayland", true), "an XIM client under Xwayland");
        check(!sees("gtk3-im:sublime_text", "wayland", true), "an app that may be on Wayland");
        x11PressesTold = false;
        unsetenv("XDG_SESSION_TYPE");
    }

    // The core keeps both keys of a doubled tone key in a word the user added, whatever else is on.
    void testOwnWordsWithGuessingOff(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        fs::create_directories(paths.configDir);
        fs::create_directories(paths.dataDir);
        std::ofstream(fs::path(paths.configDir) / "ngosen.conf") << "GuessDiacritics=False\nFixTypos=False\nLearnDiacritics=False\nFixMisspellings=False\n";
        check(IBusResources(paths).ownWords() == 0, "no table is read while nothing needs it");
        std::ofstream(fs::path(paths.dataDir) / "my-words") << "ngosen-my-words 1\nbarre\n";
        check(IBusResources(paths).ownWords() != 0, "the user's words are read with guessing and fixing off");
    }

    using Answer = std::pair<std::string, std::string>;

    void testOpenApps(const fs::path& root) {
        IBusResources resources(pathsIn(root));
        check(resources.answerAsk("OpenApps", "") == Answer{"true", ""}, "open apps: none before the first key");
        for (const char* app : {"kate", "firefox", "", "window:12", "two\nlines", "bad\xff", "io.github.ngosen.IBusNgoSen", "kate"})
            resources.noteApp(app);
        check(resources.answerAsk("OpenApps", "") == Answer{"true", "kate\nfirefox"}, "open apps: each once, the latest first, only names that last");
    }

    // The settings load only between words, and the window asks right after it saves one.
    void testAsksWithTheTableClosed(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        fs::create_directories(paths.configDir);
        const fs::path    settings = fs::path(paths.configDir) / "ngosen.conf";
        const std::string off      = "GuessDiacritics=False\nFixTypos=False\nLearnDiacritics=False\nFixMisspellings=False\n";
        const std::string saved    = "timsen-personal 1\n1\t5\tblorpt\n";
        std::ofstream(settings) << off;
        IBusResources resources(paths);
        check(resources.answerAsk("LearnedNewWords", "") == Answer{"false", ""}, "new words: none to list with learning off");
        check(resources.answerAsk("ForgetLearnedWord", "blorpt") == Answer{"closed", ""}, "new words: none to forget with learning off");
        check(resources.answerAsk("ImportLearned", saved) == Answer{"closed", ""}, "new words: a file is not taken in with learning off");
        check(resources.answerAsk("ReloadMyWords", "") == Answer{"closed", ""}, "own words: no file, nothing to open");
        std::ofstream(settings) << off << "LearnDiacritics=True\n";
        check(resources.answerAsk("ImportLearned", saved) == Answer{"imported", ""}, "new words: a file is taken in once learning is saved as on");
        check(resources.answerAsk("LearnedNewWords", "").second.find("blorpt\t5") != std::string::npos, "new words: what was taken in is listed");
    }

    // The settings window writes the file, then asks the engine to read it.
    void testTheFirstOwnWordOpensTheTable(const fs::path& root) {
        const SettingsPaths paths = pathsIn(root);
        fs::create_directories(paths.configDir);
        std::ofstream(fs::path(paths.configDir) / "ngosen.conf") << "GuessDiacritics=False\nFixTypos=False\nLearnDiacritics=False\nFixMisspellings=False\n";
        IBusResources resources(paths);
        std::ofstream(fs::path(paths.dataDir) / "my-words") << "ngosen-my-words 1\nbarre\n";
        check(resources.answerAsk("ReloadMyWords", "") == Answer{"loaded", ""}, "own words: the first one is read with learning off");
        check(resources.ownWords() != 0, "own words: the first one opens the table");
    }

    // The core ends the word on a key with a modifier.
    void testShiftForCharacters() {
        const auto shortcut = [](guint sym, guint state) { return IBusKeyPress(sym, 0, state).hasModifier(); };
        check(!shortcut(IBUS_KEY_V, IBUS_SHIFT_MASK), "Shift+V types a letter");
        check(!shortcut(IBUS_KEY_exclam, IBUS_SHIFT_MASK), "Shift+1 types a character");
        check(!shortcut(IBUS_KEY_KP_5, IBUS_SHIFT_MASK), "Shift on a keypad digit");
        check(shortcut(IBUS_KEY_v, IBUS_CONTROL_MASK), "Ctrl+V is a shortcut");
        check(shortcut(IBUS_KEY_V, IBUS_CONTROL_MASK | IBUS_SHIFT_MASK), "Ctrl+Shift+V is a shortcut");
        check(shortcut(IBUS_KEY_Return, IBUS_SHIFT_MASK), "Shift+Enter is a shortcut");
        check(shortcut(IBUS_KEY_space, IBUS_SHIFT_MASK), "Shift+Space is a shortcut");
        check(shortcut(IBUS_KEY_Left, IBUS_SHIFT_MASK), "Shift+Left is a shortcut");
    }

} // namespace

int main() {
    // The real X senders stay unused, so only the recorders above take keys.
    unsetenv("DISPLAY");
    unsetenv("WAYLAND_DISPLAY");
    testXTest();
    testXSend();
    testSteamKeepsItsLetters();
    testTimedKeys();
    testShellFields();
    testShellAddressBar();
    testAppNameAfterFocus();
    testCursorMoves();
    testXimField();
    testShellPressesKeys();
    testCandidates();
    testCandidateNumbers();
    testWaylandSession();
    char        pattern[] = "/tmp/ngosen-host-XXXXXX";
    const char* dir       = mkdtemp(pattern);
    if (dir == nullptr)
        return 2;
    testSeesClicks(fs::path(dir) / "clicks");
    testOwnWordsWithGuessingOff(fs::path(dir) / "own-words");
    testOpenApps(fs::path(dir) / "open-apps");
    testAsksWithTheTableClosed(fs::path(dir) / "asks");
    testTheFirstOwnWordOpensTheTable(fs::path(dir) / "first-word");
    fs::remove_all(dir);
    testShiftForCharacters();
    if (failures == 0)
        std::cout << "all host checks passed\n";
    return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
