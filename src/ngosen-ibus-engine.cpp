/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include "ngosen-ibus-engine.h"
#include "ngosen-ibus-i18n.h"

#include "ngosen-globals.h"
#include "ngosen-ibus-announce.h"
#include "ngosen-ibus-app-modes.h"
#include "ngosen-ibus-host.h"
#include "ngosen-ibus-keys.h"
#include "ngosen-ibus-menu.h"
#include "ngosen-ibus-mode-menu.h"
#include "ngosen-ibus-program-name.h"
#include "ngosen-ibus-resources.h"
#include "ngosen-ibus-shell.h"
#include "ngosen-ibus-typing-log.h"
#include "ngosen-log.h"
#include "ngosen-pointer.h"
#include "ngosen-state.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <filesystem>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <utility>

namespace {

    ngosen::IBusResources& resources() {
        static ngosen::IBusResources instance(ngosen::SettingsPaths::fromEnvironment());
        return instance;
    }

    // What the toggle key last chose anywhere; apps it never switched follow it, as in the fcitx5 edition.
    bool              englishOn = false;

    ngosen::AppModes& appModes() {
        static ngosen::AppModes modes(resources().paths().appModesFile());
        return modes;
    }

    ngosen::AppSwitches& appSwitches() {
        static ngosen::AppSwitches switches(resources().paths().appSwitchesFile());
        return switches;
    }

    ngosen::AppChoices& inputMethodApps() {
        static ngosen::AppChoices apps(resources().paths().inputMethodAppsFile(), ngosen::inputMethodNames());
        return apps;
    }

    ngosen::AppChoices& charsetApps() {
        static ngosen::AppChoices apps(resources().paths().charsetAppsFile(), ngosen::charsetNames());
        return apps;
    }

    ngosen::AppList& vimApps() {
        static ngosen::AppList apps(resources().paths().vimAppsFile(), ngosen::VimAppsHeader);
        return apps;
    }

    ngosen::AppList& teencodeApps() {
        static ngosen::AppList apps(resources().paths().teencodeAppsFile(), ngosen::TeencodeAppsHeader);
        return apps;
    }

    ngosen::AppList& latexApps() {
        static ngosen::AppList apps(resources().paths().latexAppsFile(), ngosen::LatexAppsHeader);
        return apps;
    }

    bool markExists(const std::string& path) {
        return g_file_test(path.c_str(), G_FILE_TEST_EXISTS);
    }

    void writeMark(const std::string& path) {
        if (!ngosen::writeFileAtomically(path, ""))
            NGOSEN_WARN("Cannot write " + path);
    }

    // Marked only once sent, so a session without notifications tries again next time.
    void announceLearning() {
        static bool pending = false;
        const auto& o       = resources().settings().options;
        const auto  mark    = resources().paths().learningAnnouncedMark();
        if (pending || !o.learnsWords() || resources().diacriticsStatus().first != "loaded" || markExists(mark))
            return;
        pending = true;
        std::string title, body;
        if (o.guessDiacritics) {
            title = _("Đoán dấu adds marks as you type");
            body  = _("Words typed without marks get them, and slipped keys are fixed. In most apps, Backspace right after the space gives "
                       "back what you typed. To guess better, it keeps the words you type with marks on this computer. See what it learned, "
                       "forget it or turn it off on the Typing page.");
        } else if (o.fixTypos) {
            title = _("Ngó Sen fixes slipped keys as you type");
            body  = _("Words with a slipped key are fixed and keep the marks you typed. In most apps, Backspace right after the space "
                       "gives back what you typed. To fix better, it keeps the words you type with marks on this computer. See what "
                       "it learned, forget it or turn it off on the Typing page.");
        } else {
            title = _("Ngó Sen learns the words you type");
            body  = _("It keeps the words you type with marks on this computer and changes none of them, so that adding marks and "
                       "fixing typos guess better once you turn them on. See what it learned, forget it or turn it off on the "
                       "Typing page.");
        }
        ngosen::announce(
            title, body, 5, [] { ngosen::openSettingsPage("guessing"); },
            [mark](bool sent) {
                pending = false;
                if (sent)
                    writeMark(mark);
            });
    }

    // The core tells the first abbreviation it expanded once asked to watch for it.
    void announceShorthandIfUsed() {
        static bool awaiting = false;
        static bool told     = false;
        const auto  mark     = resources().paths().shorthandAnnouncedMark();
        if (told || !resources().settings().options.chatShorthand)
            return;
        // Looked up once, not at every key.
        if (!awaiting && markExists(mark)) {
            told = true;
            return;
        }
        if (!awaiting) {
            resources().awaitShorthandUse();
            awaiting = true;
        }
        std::string first = resources().takeFirstShorthandUse();
        if (first.empty())
            return;
        awaiting = false;
        told     = true;
        if (const auto tab = first.find('\t'); tab != std::string::npos)
            first.replace(tab, 1, " → ");
        ngosen::announce(
            first,
            _("Ngó Sen expanded a chat abbreviation. Press Backspace right after the space to get back what you typed. See the list or turn "
              "this off on the Quick typing page."),
            0, [] { ngosen::openSettingsPage("macros"); },
            [mark](bool sent) {
                if (sent)
                    writeMark(mark);
            });
    }

    // The client of the field typed in last. With use-global-engine on, the default, one engine serves
    // every field, so this is all that is left of it once the focus is in the fake context.
    std::string lastClient;

    // In the fake context the menu is about the field typed in last. For GNOME Shell the portal names
    // the app focused now, so an app closed since then keeps its own choice.
    std::string currentApp(const ngosen::IBusHost& host) {
        if (host.inFakeContext())
            return ngosen::modeAppName(ngosen::programOf(lastClient));
        return ngosen::modeAppName(ngosen::programOf(host.client()));
    }

    ngosen::TypingState::OwnTyping ownTyping(const ngosen::IBusHost& host) {
        const std::string app = currentApp(host);
        return {inputMethodApps().find(app), charsetApps().find(app)};
    }

    // In Preedit every word goes into the preedit; in Sen the core picks for each word whether it goes
    // straight into the field or into the preedit.
    ngosen::Mode sharedVietnameseMode() {
        return resources().settings().directTyping ? ngosen::Mode::Sen : ngosen::Mode::Preedit;
    }

    bool toggleEachApp() {
        return resources().settings().toggleEachApp;
    }

    // As in the fcitx5 edition. Switching every app, Off from the menu keeps an app in English and the
    // toggle key decides for the rest. Switching each app, the toggle key's last choice in the app
    // decides, else the mode picked for it, else the last switch anywhere. A mode picked for the app
    // then wins over the shared one.
    ngosen::Mode pickedMode(const ngosen::IBusHost& host) {
        const std::string app  = currentApp(host);
        const auto        mode = appModes().find(app);
        const bool vietnamese = !toggleEachApp() ? mode != ngosen::AppMode::Off && !englishOn : appSwitches().find(app).value_or(mode ? *mode != ngosen::AppMode::Off : !englishOn);
        if (!vietnamese)
            return ngosen::Mode::Off;
        if (mode == ngosen::AppMode::Sen)
            return ngosen::Mode::Sen;
        if (mode == ngosen::AppMode::Preedit)
            return ngosen::Mode::Preedit;
        return sharedVietnameseMode();
    }

    ngosen::Mode typingMode(const ngosen::IBusHost& host) {
        const ngosen::Mode mode = pickedMode(host);
        return mode == ngosen::Mode::Sen && host.losesLetters() ? ngosen::Mode::Preedit : mode;
    }

    ngosen::MenuMode menuModeOf(ngosen::Mode mode) {
        return mode == ngosen::Mode::Off ? ngosen::MenuMode::Off : mode == ngosen::Mode::Sen ? ngosen::MenuMode::Sen : ngosen::MenuMode::Preedit;
    }

    ngosen::Mode modeOfMenu(ngosen::MenuMode mode) {
        return mode == ngosen::MenuMode::Off ? ngosen::Mode::Off : mode == ngosen::MenuMode::Sen ? ngosen::Mode::Sen : ngosen::Mode::Preedit;
    }

    bool typesEnglish() {
        return realMode == ngosen::Mode::Off;
    }

    const char* modeName(ngosen::Mode mode) {
        return mode == ngosen::Mode::Off ? "Off" : mode == ngosen::Mode::Sen ? "Sen" : "Preedit";
    }

    const std::vector<ngosen::KeyChord>& toggleChords() {
        static std::vector<ngosen::KeyChord> chords;
        static unsigned                      generation = ~0U;
        if (generation != resources().generation()) {
            chords.clear();
            for (const auto& key : resources().settings().toggleKeys) {
                if (const auto chord = ngosen::parseToggleKey(key))
                    chords.push_back(*chord);
            }
            generation = resources().generation();
        }
        return chords;
    }

    bool isToggleKey(guint keyval, guint state) {
        const auto& chords = toggleChords();
        return std::any_of(chords.begin(), chords.end(), [&](const ngosen::KeyChord& chord) { return ngosen::matchesKey(chord, keyval, state); });
    }

    // As in the fcitx5 edition, a tap of a modifier-only key toggles once every modifier is up, and
    // Ctrl+Shift as Shift comes up, so Ctrl+Shift+T does not. A key with a letter such as Alt+Z
    // toggles on its first press, and the app sees neither its press nor its release.
    struct ToggleTap {
        bool     armed        = false;
        bool     pending      = false;
        bool     ctrlShift    = false;
        bool     retypeLater  = false;
        gint64   since        = 0;
        unsigned clicks       = 0;
        guint    swallowedKey = 0;
        bool     chordHeld    = false;
    };

    // Longer than this is a hold, such as Ctrl+Shift with a click. As long as in fcitx5, so a slow tap still counts.
    constexpr gint64 TapMicroseconds = 1000000;

    // Counted by the X11 click watcher, so a click between the keys of a tap cancels it.
    std::atomic<unsigned> clicksSeen{0};

    void                  applyTypingMode(ngosen::IBusHost& host) {
        realMode = typingMode(host);
        host.setDirectTyping(realMode == ngosen::Mode::Sen);
        // Every mode needs to know whether the Shell drops forwarded keys; the extension is still
        // enabled only for Sen.
        ngosen::watchShell(ngosen::SettingsPaths::fromEnvironment().extensionEnabledMark());
    }

    struct Session {
        ngosen::IBusHost*                    host = nullptr;
        std::unique_ptr<ngosen::TypingState> state;
        unsigned                             generation = 0;
        ToggleTap                            tap;
        bool                                 showsNotice = false;
        bool                                 menuOpen    = false;
        // Vim mode, teencode and LaTeX symbols for the field in focus when its app has no name to keep them under, as
        // fcitx5 keeps them for the field.
        // Between enable and disable, while Ngó Sen is the input method of this context.
        bool enabled      = true;
        bool vimHere      = false;
        bool teencodeHere = false;
        bool latexHere    = false;
        // Where this field's choices are kept when it loses focus.
        std::string context;
        // The app the last key went to. GNOME Shell relays every app through one context, so the app
        // can change with no focus change.
        std::string app;
        // The terminal program the menu last opened for, when that was sure.
        std::optional<ngosen::EngineResources::ProgramTyped> menuProgram;
        guint                                                menuCursor = 0;
        guint                                                menuTimer  = 0;
        guint                                                clickTimer = 0;
        guint                                                resetTimer = 0;
        // The last key press or the opening of the menu, whichever came later.
        gint64 menuQuietSince = 0;
        // Clicks seen up to the opening of the menu; a click queued before it must not close it.
        unsigned menuClicks = 0;
        // The key whose release the app must not see, as it never saw the press.
        guint menuKeyDown = 0;
        // The last press of the convert key, 0 once released.
        gint64 convertKeyAt = 0;

        // GNOME Shell does not mark repeats, so a press soon after another without a release is one.
        bool holdsConvertKey(guint keycode) const {
            constexpr gint64 longestRepeatDelayUs = 3000000; // GNOME's settings go up to 2 seconds
            return keycode != 0 && keycode == menuKeyDown && g_get_monotonic_time() - convertKeyAt < longestRepeatDelayUs;
        }

        // The word ends in the mode it was typed in, and the core drops what it held for it. True when
        // the language changed, which the panel has to show.
        bool applyMode() {
            const bool wasEnglish = typesEnglish();
            state->commitBuffer();
            state->resetAfterAppCommit(false);
            applyTypingMode(*host);
            // Still the same field, so as in fcitx5 Sen keeps what it learned of it and the keys for Cứu chữ.
            if (realMode == ngosen::Mode::Sen)
                state->activate(ngosen::Mode::Sen, false);
            return typesEnglish() != wasEnglish;
        }

        // As fcitx5 does when GNOME Shell focuses another app: nothing typed in the app left behind is Cứu
        // chữ's to offer here, and keys it got in English are no abbreviation here.
        bool leaveAppIfChanged() {
            std::string now = currentApp(*host);
            if (now == app)
                return false;
            app = std::move(now);
            state->leaveApp();
            if (typesEnglish())
                state->reset();
            return true;
        }

        // GNOME's portal may name the app only after focus-in, so the mode follows the app between words.
        // True when the language changed.
        bool followApp() {
            if (host->hasPreedit() || state->holdsWord() || typingMode(*host) == realMode)
                return false;
            const bool wasEnglish = typesEnglish();
            applyTypingMode(*host);
            NGOSEN_INFO(std::string("Typing mode for the app: ") + modeName(realMode));
            if (realMode == ngosen::Mode::Sen)
                state->activate(ngosen::Mode::Sen, false);
            return typesEnglish() != wasEnglish;
        }

        // Only between words: a new engine would drop the word being typed, underlined or already in
        // the field. True when the language changed, which the menu has to show.
        bool applyNewSettings() {
            if (host->hasPreedit() || state->holdsWord())
                return false;
            bool languageChanged = false;
            // The toggle key writes the marker too; reading it back then changes nothing.
            if (resources().takeEnglishChange()) {
                if (const bool english = ngosen::readEnglishOn(resources().paths()); english != englishOn) {
                    englishOn       = english;
                    languageChanged = applyMode();
                }
            }
            resources().reloadIfChanged();
            if (generation == resources().generation())
                return languageChanged;
            // A new switch scope may change the language too.
            const bool wasEnglish = typesEnglish();
            applyTypingMode(*host);
            state->setEngine();
            generation = resources().generation();
            return languageChanged || typesEnglish() != wasEnglish;
        }
    };

} // namespace

struct NgoSenEngine {
    IBusEngine parent;
    Session*   session;
};

struct NgoSenEngineClass {
    IBusEngineClass parent;
};

G_DEFINE_TYPE(NgoSenEngine, ngosen_engine, IBUS_TYPE_ENGINE)

namespace {

    Session* sessionOf(IBusEngine* engine) {
        return reinterpret_cast<NgoSenEngine*>(engine)->session;
    }

    void showLanguage(IBusEngine* engine) {
        if (Session* session = sessionOf(engine))
            session->host->showNotice(typesEnglish() ? _("English") : _("Vietnamese"));
    }

    // What the menu last said the app in use has of its own.
    ngosen::TypingState::OwnTyping shownOwn;
    // Whether the menu last had the item that opens the app's settings.
    bool shownAppItem = false;

    void showMenu(IBusEngine* engine, const ngosen::IBusSettings& settings, bool clicked = false);
    void showLanguageItem(IBusEngine* engine);

    // Clears a menu left where no click reaches the engine.
    constexpr guint MenuTimeoutMs = 5000;
    // The panel picks an item on button press, so a click on the menu itself is handled first.
    constexpr guint MenuClickDelayMs = 100;
    // How long a reset waits for the focus out that may follow it.
    constexpr guint ResetBeforeFocusOutMs = 20;
    // A report this soon after the menu opens or a key answers the commit or the key, not a click.
    constexpr gint64 MenuEchoUs = 250000;

    void             stopTimer(guint& id) {
        if (id != 0)
            g_source_remove(id);
        id = 0;
    }

    // A click in the field or a change the app made itself; the app has committed the preedit. A
    // sentence begun with Enter, which also resets GTK fields, still capitalizes.
    void applyReset(Session& session) {
        stopTimer(session.resetTimer);
        // Firefox and Chromium on X11 reset after keys they are let through. As in the fcitx5 edition, a word
        // typed straight in survives that while the engine sees clicks itself.
        const ngosen::IBusHost& host = *session.host;
        if (ngosen::clicksWatched.load(std::memory_order_acquire) && host.typesWithKeys() && !host.hasPreedit() && !session.state->isEmptyHistory())
            return;
        session.state->resetAfterAppCommit(false);
    }

    void applyPendingReset(Session& session) {
        if (session.resetTimer != 0)
            applyReset(session);
    }

    gboolean resetNow(gpointer data) {
        Session* session    = sessionOf(static_cast<IBusEngine*>(data));
        session->resetTimer = 0;
        applyReset(*session);
        return G_SOURCE_REMOVE;
    }

    void closeModeMenu(IBusEngine* engine, Session& session) {
        stopTimer(session.menuTimer);
        stopTimer(session.clickTimer);
        if (!session.menuOpen)
            return;
        session.menuOpen = false;
        ibus_engine_hide_lookup_table(engine);
        session.host->setMenuOpen(false);
    }

    void openModeMenu(IBusEngine* engine, Session& session);

    void offerToRetype(Session& session) {
        // A click moving the cursor must be seen, or the offer would replace text somewhere else. An
        // address bar may select its completion after the typed text, which the deletion would take first.
        if (!typesEnglish() && !session.host->inFakeContext() && session.host->seesCursorMoves() && !session.host->field().url)
            session.state->offerRetype();
    }

    // As for an app set to Off: the menu that opens can give the terminal program Vietnamese again.
    bool explainEnglishProgram(IBusEngine* engine, Session& session, bool menuWasOpen) {
        if (menuWasOpen)
            return session.menuProgram && session.menuProgram->english;
        if (session.host->inFakeContext() || !session.state->typesInEnglishProgram())
            return false;
        const auto program = session.state->programTyped();
        if (!program || !program->english)
            return false;
        NGOSEN_INFO("Toggle key in a terminal program kept in English");
        openModeMenu(engine, session);
        return true;
    }

    void toggleLanguage(IBusEngine* engine, Session& session, bool offerRetype = true) {
        const bool        menuWasOpen = session.menuOpen;
        const std::string app         = currentApp(*session.host);
        closeModeMenu(engine, session);
        // Switching every app would leave this one in English anyway; the menu can change its Off.
        if (!toggleEachApp() && appModes().find(app) == ngosen::AppMode::Off) {
            NGOSEN_INFO("Toggle key in " + app + ", which the menu keeps in English");
            // With no field, as from the top bar menu, the menu has nowhere to go.
            if (session.host->inFakeContext())
                session.host->showNotice(_("This app is set to English"));
            else if (!menuWasOpen)
                openModeMenu(engine, session);
            return;
        }
        if (explainEnglishProgram(engine, session, menuWasOpen))
            return;
        // Read again: the portal or a restore may have changed the app's language since the last key.
        const bool vietnamese = toggleEachApp() ? typingMode(*session.host) == ngosen::Mode::Off : englishOn;
        if (toggleEachApp() && !app.empty() && !appSwitches().set(app, vietnamese))
            NGOSEN_WARN("Cannot save the language for " + app);
        englishOn = !vietnamese;
        ngosen::saveEnglishOn(resources().paths(), englishOn);
        session.applyMode();
        NGOSEN_INFO(std::string("Toggle key: ") + (typesEnglish() ? "English" : "Vietnamese"));
        showLanguageItem(engine);
        // With no field the panel shows a notice as a window of its own, and there is nothing to retype.
        if (session.host->inFakeContext())
            return;
        showLanguage(engine);
        session.showsNotice = true;
        if (offerRetype)
            offerToRetype(session);
    }

    // True when the app must not see this key.
    bool handleToggleKey(IBusEngine* engine, Session& session, guint keyval, guint state) {
        ToggleTap& tap      = session.tap;
        const bool release  = (state & IBUS_RELEASE_MASK) != 0;
        const bool modifier = ngosen::IBusKeyPress(keyval, 0, state).isModifier();
        if (release && tap.swallowedKey != 0 && ibus_keyval_to_lower(keyval) == tap.swallowedKey) {
            tap.swallowedKey = 0;
            tap.chordHeld    = false;
            return true;
        }
        if (!release && !modifier) {
            tap.armed = tap.pending = tap.retypeLater = false;
            if (!isToggleKey(keyval, state))
                return false;
            // A held chord repeats; only its first press switches.
            if (!tap.chordHeld)
                toggleLanguage(engine, session);
            tap.chordHeld    = true;
            tap.swallowedKey = ibus_keyval_to_lower(keyval);
            return true;
        }
        if (!modifier)
            return false;
        if (!release) {
            // Nothing else held means every key went up, even if a grab ate the last release.
            if (tap.pending && ngosen::otherModifierHeld(keyval, state))
                return false;
            tap.pending = false;
            // A held key repeats; the hold counts from the first press.
            const bool matched = isToggleKey(keyval, state);
            if (matched && !tap.armed) {
                tap.since  = g_get_monotonic_time();
                tap.clicks = clicksSeen.load(std::memory_order_acquire);
            }
            tap.armed     = matched;
            tap.ctrlShift = matched && ngosen::holdsOnlyCtrlShift(keyval, state);
            if (!matched)
                tap.retypeLater = false;
            return false;
        }
        // A grab can eat the release of the letter, so a modifier release ends the chord too.
        tap.chordHeld = false;
        if (tap.armed && isToggleKey(keyval, state)) {
            tap.armed   = false;
            tap.pending = true;
        }
        const bool otherHeld = ngosen::otherModifierHeld(keyval, state);
        // Shift switches as it comes up, so tapping it again with Ctrl still held switches back.
        const bool shiftUp = tap.ctrlShift && (keyval == IBUS_KEY_Shift_L || keyval == IBUS_KEY_Shift_R);
        if (tap.pending && (!otherHeld || shiftUp)) {
            tap.pending = false;
            // Where clicks are not watched, only the time tells a tap from Ctrl+Shift with a click.
            if (g_get_monotonic_time() - tap.since <= TapMicroseconds && clicksSeen.load(std::memory_order_acquire) == tap.clicks) {
                // With Ctrl still down the deletions would reach the app as Ctrl+BackSpace.
                tap.retypeLater = otherHeld;
                toggleLanguage(engine, session, !otherHeld);
                return false;
            }
        }
        if (!otherHeld && std::exchange(tap.retypeLater, false))
            offerToRetype(session);
        return false;
    }

    bool vimModeHere(const Session& session) {
        const std::string app = currentApp(*session.host);
        return app.empty() ? session.vimHere : vimApps().has(app);
    }

    bool teencodeHere(const Session& session) {
        const std::string app = currentApp(*session.host);
        return app.empty() ? session.teencodeHere : teencodeApps().has(app);
    }

    bool latexHere(const Session& session) {
        const std::string app = currentApp(*session.host);
        return app.empty() ? session.latexHere : latexApps().has(app);
    }

    ngosen::MenuSwitches switchesHere(const Session& session) {
        return {vimModeHere(session), teencodeHere(session), latexHere(session), session.menuProgram};
    }

    std::vector<ngosen::MenuItem> menuItems(const Session& session) {
        auto items = ngosen::modeMenuItems(resources().settings(), switchesHere(session));
        // Enter on the row the menu starts at must not save Steam's stand-in mode for every app.
        const ngosen::Mode mode    = realMode;
        const auto         current = menuModeOf(mode == ngosen::Mode::Preedit && session.host->losesLetters() ? pickedMode(*session.host) : mode);
        for (auto& item : items)
            item.current = item.mode == current;
        return items;
    }

    // Names the app the menu changes, since a pick is kept for that app alone.
    std::string menuTitle(const Session& session) {
        const std::string app = ngosen::appDisplayName(currentApp(*session.host));
        if (app.empty())
            return _("Typing mode");
        std::string title = _("Typing mode for {app}");
        if (const size_t at = title.find("{app}"); at != std::string::npos)
            title.replace(at, 5, app);
        return title;
    }

    void showModeMenu(IBusEngine* engine, const Session& session) {
        ibus_engine_update_lookup_table(engine, ngosen::newModeMenuTable(menuItems(session), session.menuCursor), TRUE);
    }

    // Both timers stop before the session goes, so the engine they hold is still alive when they fire.
    gboolean closeIdleMenu(gpointer data) {
        auto*    engine    = static_cast<IBusEngine*>(data);
        Session* session   = sessionOf(engine);
        session->menuTimer = 0;
        closeModeMenu(engine, *session);
        return G_SOURCE_REMOVE;
    }

    void closeModeMenuLater(IBusEngine* engine, Session& session) {
        stopTimer(session.menuTimer);
        session.menuTimer = g_timeout_add(MenuTimeoutMs, closeIdleMenu, engine);
    }

    gboolean closeClickedMenu(gpointer data) {
        auto*    engine     = static_cast<IBusEngine*>(data);
        Session* session    = sessionOf(engine);
        session->clickTimer = 0;
        closeModeMenu(engine, *session);
        return G_SOURCE_REMOVE;
    }

    // A click that may not have moved the caret; the menu closes unless a key comes first.
    void pointerClicked(IBusEngine* engine, Session& session) {
        if (!session.menuOpen)
            return;
        stopTimer(session.clickTimer);
        session.clickTimer = g_timeout_add(MenuClickDelayMs, closeClickedMenu, engine);
    }

    // Nothing for a name that would not come back the same from its file.
    std::optional<ngosen::EngineResources::ProgramTyped> programHere(Session& session) {
        auto program = session.state->programTyped();
        if (program && (program->name.empty() || program->name[0] == '#' || program->name.find('\n') != std::string::npos))
            program.reset();
        return program;
    }

    void openModeMenu(IBusEngine* engine, Session& session) {
        session.menuProgram = programHere(session);
        // The word ends before the menu, as in the fcitx5 edition.
        session.state->commitBuffer();
        session.state->resetAfterAppCommit(false);
        session.menuOpen   = true;
        session.menuCursor = 0;
        // As in fcitx5 the cursor starts on the mode the app types in.
        const auto items = menuItems(session);
        for (guint i = 0; i < items.size(); ++i) {
            if (items[i].current)
                session.menuCursor = i;
        }
        session.host->setMenuOpen(true, menuTitle(session));
        showModeMenu(engine, session);
        // A click before the menu opened would close it at once.
        g_mouse_clicked.store(false, std::memory_order_release);
        session.menuQuietSince = g_get_monotonic_time();
        session.menuClicks     = clicksSeen.load(std::memory_order_acquire);
        stopTimer(session.clickTimer);
        closeModeMenuLater(engine, session);
    }

    // As in fcitx5, a pick is kept for the app unless it is the mode the app gets anyway; Off and picks made
    // while English is on everywhere are always kept, or the app would follow the shared language instead.
    // An app without a name of its own changes the shared mode and language instead.
    void keepMode(ngosen::IBusHost& host, ngosen::MenuMode mode) {
        const std::string app = currentApp(host);
        if (!app.empty()) {
            // Switching every app, a typing mode picked for one means Vietnamese, as in fcitx5.
            if (!toggleEachApp() && mode != ngosen::MenuMode::Off && englishOn) {
                englishOn = false;
                ngosen::saveEnglishOn(resources().paths(), englishOn);
            }
            std::optional<ngosen::AppMode> kept;
            if (mode == ngosen::MenuMode::Off)
                kept = ngosen::AppMode::Off;
            else if (englishOn || modeOfMenu(mode) != sharedVietnameseMode())
                kept = mode == ngosen::MenuMode::Sen ? ngosen::AppMode::Sen : ngosen::AppMode::Preedit;
            if (!appModes().set(app, kept))
                NGOSEN_WARN("Cannot save the typing mode for " + app);
            // A mode picked for the app wins over where the toggle key last left it.
            if (toggleEachApp() && !appSwitches().set(app, std::nullopt))
                NGOSEN_WARN("Cannot save the language for " + app);
            return;
        }
        if (const bool english = mode == ngosen::MenuMode::Off; english != englishOn) {
            englishOn = english;
            ngosen::saveEnglishOn(resources().paths(), englishOn);
        }
        if (mode == ngosen::MenuMode::Off)
            return;
        const bool           direct = mode == ngosen::MenuMode::Sen;
        ngosen::IBusSettings saved;
        // Applied at once, since the next key may come before the file monitor reports the write.
        if (resources().settings().directTyping != direct && resources().saveSetting("DirectTyping", direct ? "True" : "False", saved))
            resources().noticeChange();
    }

    void switchVimMode(IBusEngine* engine, Session& session) {
        closeModeMenu(engine, session);
        const bool        on  = !vimModeHere(session);
        const std::string app = currentApp(*session.host);
        if (app.empty())
            session.vimHere = on;
        else if (!vimApps().set(app, on))
            NGOSEN_WARN("Cannot save Vim mode for " + app);
        session.state->setVimKeys(on);
        const char* label = on ? _("Vim mode: on") : _("Vim mode: off");
        NGOSEN_INFO(std::string("Mode menu: ") + label);
        session.host->showNotice(label);
        session.showsNotice = true;
    }

    void switchTeencode(IBusEngine* engine, Session& session) {
        closeModeMenu(engine, session);
        const bool        on  = !teencodeHere(session);
        const std::string app = currentApp(*session.host);
        if (app.empty())
            session.teencodeHere = on;
        else if (!teencodeApps().set(app, on))
            NGOSEN_WARN("Cannot save teencode for " + app);
        session.state->setTeencodeOn(on);
        const char* label = on ? _("Teencode: on") : _("Teencode: off");
        NGOSEN_INFO(std::string("Mode menu: ") + label);
        session.host->showNotice(label);
        session.showsNotice = true;
    }

    // Off by default: \alpha must stay as typed where people write LaTeX itself.
    void switchLatex(IBusEngine* engine, Session& session) {
        closeModeMenu(engine, session);
        const bool        on  = !latexHere(session);
        const std::string app = currentApp(*session.host);
        if (app.empty())
            session.latexHere = on;
        else if (!latexApps().set(app, on))
            NGOSEN_WARN("Cannot save LaTeX symbols for " + app);
        session.state->setLatexOn(on);
        const char* label = on ? _("LaTeX symbols: on") : _("LaTeX symbols: off");
        NGOSEN_INFO(std::string("Mode menu: ") + label);
        session.host->showNotice(label);
        session.showsNotice = true;
    }

    void switchProgram(IBusEngine* engine, Session& session, const std::string& label) {
        closeModeMenu(engine, session);
        const auto program = session.menuProgram;
        if (!program)
            return;
        if (program->english)
            session.state->takeVietnameseAgain(program->name);
        else
            session.state->keepInEnglish(program->name);
        resources().switchProgram(program->name, !program->english);
        NGOSEN_INFO("Mode menu: " + label);
        session.host->showNotice(label);
        session.showsNotice = true;
    }

    void pickMode(IBusEngine* engine, Session& session, const ngosen::MenuItem& item) {
        if (item.mode == ngosen::MenuMode::Program) {
            switchProgram(engine, session, item.label);
            return;
        }
        if (item.mode == ngosen::MenuMode::Vim) {
            switchVimMode(engine, session);
            return;
        }
        if (item.mode == ngosen::MenuMode::Teencode) {
            switchTeencode(engine, session);
            return;
        }
        if (item.mode == ngosen::MenuMode::Latex) {
            switchLatex(engine, session);
            return;
        }
        closeModeMenu(engine, session);
        keepMode(*session.host, item.mode);
        if (session.applyMode())
            showLanguageItem(engine);
        NGOSEN_INFO("Mode menu: " + item.label);
        session.host->showNotice(item.label);
        session.showsNotice = true;
    }

    void moveMenuCursor(IBusEngine* engine, Session& session, int step) {
        const auto count   = static_cast<int>(menuItems(session).size());
        session.menuCursor = static_cast<guint>((static_cast<int>(session.menuCursor) + step + count) % count);
        showModeMenu(engine, session);
        closeModeMenuLater(engine, session);
    }

    // False when the key goes on to type.
    bool applyMenuKey(IBusEngine* engine, Session& session, const ngosen::MenuKey& key, guint keyval) {
        const auto items = menuItems(session);
        // A restore may hide items while the menu is open.
        if (items.empty() || key.kind == ngosen::MenuKey::Pass) {
            closeModeMenu(engine, session);
            return false;
        }
        session.menuCursor = std::min(session.menuCursor, static_cast<guint>(items.size() - 1));
        switch (key.kind) {
            case ngosen::MenuKey::Close: closeModeMenu(engine, session); break;
            case ngosen::MenuKey::Up: moveMenuCursor(engine, session, -1); break;
            case ngosen::MenuKey::Down: moveMenuCursor(engine, session, 1); break;
            case ngosen::MenuKey::PickCursor: pickMode(engine, session, items[session.menuCursor]); break;
            case ngosen::MenuKey::Pick:
                for (const auto& item : items) {
                    if (item.mode == key.mode)
                        pickMode(engine, session, item);
                }
                break;
            case ngosen::MenuKey::TypeMenuKey: {
                closeModeMenu(engine, session);
                gchar text[8] = {};
                if (const gunichar c = ibus_keyval_to_unicode(key.typed != 0 ? key.typed : keyval); c != 0) {
                    g_unichar_to_utf8(c, text);
                    session.host->commitText(text);
                }
                break;
            }
            case ngosen::MenuKey::Pass: break;
        }
        return true;
    }

    // As in fcitx5: false lets the key through, which the core asks for in a password field.
    bool convertSelection(Session& session) {
        const char* tip = nullptr;
        switch (session.state->convertSelection()) {
            case ngosen::ConvertResult::Converted: break;
            case ngosen::ConvertResult::Refused: return false;
            case ngosen::ConvertResult::Unchanged: tip = _("The selected text is the same in both charsets. Check the charsets on the Convert page."); break;
            case ngosen::ConvertResult::NoSelection:
                tip = _("Select the text to convert, then press the key again. Where an app does not allow this, paste the text into the Convert page.");
                break;
            case ngosen::ConvertResult::ConfirmRest: tip = _("The converted text is not before the cursor. Press the key again to add the rest of it here."); break;
            case ngosen::ConvertResult::ConfirmLong:
                tip = _("Not converted: more text may be selected than the app reports, and the rest would be lost. Select less than about 1,000 letters. If you did, press the "
                        "key again.");
                break;
            case ngosen::ConvertResult::ConfirmUnreported: tip = _("The app does not say whether this text is still selected. If it is, press the key again to convert it."); break;
            case ngosen::ConvertResult::Busy: tip = _("Finish the word being typed, then press the key again."); break;
        }
        if (tip != nullptr) {
            NGOSEN_INFO(std::string("Convert key: ") + tip);
            session.host->showNotice(tip);
            session.showsNotice = true;
        }
        return true;
    }

    // A terminal program kept in English gets the menu key too, unless it is a shortcut, which types nothing.
    bool typesIntoProgram(const Session& session, guint state) {
        constexpr guint modifiers = IBUS_SHIFT_MASK | IBUS_CONTROL_MASK | IBUS_MOD1_MASK | IBUS_MOD4_MASK | IBUS_SUPER_MASK;
        return (state & modifiers) == 0 && session.state->typesInEnglishProgram();
    }

    // True when the app must not see this key.
    bool handleModeMenu(IBusEngine* engine, Session& session, guint keyval, guint keycode, guint state) {
        if ((state & IBUS_RELEASE_MASK) != 0) {
            if (session.menuKeyDown == 0 || keycode != session.menuKeyDown)
                return false;
            session.menuKeyDown  = 0;
            session.convertKeyAt = 0;
            return true;
        }
        if (ngosen::IBusKeyPress(keyval, keycode, state).isModifier())
            return false;
        // A key the open menu passes on closes it, and goes on as if the menu had been closed.
        const bool wasOpen = session.menuOpen;
        if (wasOpen && applyMenuKey(engine, session, ngosen::menuKey(resources().settings(), keyval, state, switchesHere(session)), keyval)) {
        } else if (ngosen::convertsSelection(resources().settings(), keyval, state)) {
            // Before the menu key, as in fcitx5, so a key both settings name converts.
            // Holding the key must not answer the question its press asked.
            const bool held      = session.holdsConvertKey(keycode);
            session.convertKeyAt = g_get_monotonic_time();
            if (!held && !convertSelection(session))
                return false;
        } else if (wasOpen) {
            return false;
        } else {
            // In English the key types as usual, as in the fcitx5 edition.
            const std::string& method = session.state->inputMethod();
            const auto         keymap = method == "Custom" ? resources().customKeymap() : std::vector<ngosen::KeymapEntry>{};
            if (typesEnglish() || !ngosen::opensModeMenu(resources().settings(), method, keymap, keyval, state) || typesIntoProgram(session, state))
                return false;
            openModeMenu(engine, session);
        }
        session.menuKeyDown = keycode;
        return true;
    }

    bool isPlainEnter(guint keyval, guint state) {
        constexpr guint modifiers = IBUS_SHIFT_MASK | IBUS_CONTROL_MASK | IBUS_MOD1_MASK | IBUS_MOD4_MASK | IBUS_SUPER_MASK | IBUS_RELEASE_MASK;
        return (keyval == IBUS_KEY_Return || keyval == IBUS_KEY_KP_Enter) && (state & modifiers) == 0;
    }

    // Only a pressed key reaches the menu; a release may end a key held across a click.
    void notePressWhileMenuOpen(IBusEngine* engine, Session& session, guint state) {
        if (!session.menuOpen || (state & IBUS_RELEASE_MASK) != 0)
            return;
        session.menuQuietSince = g_get_monotonic_time();
        stopTimer(session.clickTimer);
        if (g_mouse_clicked.load(std::memory_order_acquire))
            closeModeMenu(engine, session);
    }

    // The portal may name the app after focus-in, so what the app has of its own is looked up at each key.
    void applyOwnTyping(IBusEngine* engine, Session& session) {
        resources().noteApp(session.app);
        const auto own = ownTyping(*session.host);
        session.state->setOwnTyping(own);
        if (!(own == shownOwn) || ngosen::canHaveOwnSettings(session.app) != shownAppItem)
            showMenu(engine, resources().savedSettings());
    }

    gboolean processKeyEvent(IBusEngine* engine, guint keyval, guint keycode, guint state) {
        Session* session = sessionOf(engine);
        if (session == nullptr)
            return FALSE;
        // The app has already acted on it, and the core never asked for it.
        if (session->host->sentByUs(keyval, state))
            return FALSE;
        applyPendingReset(*session);
        if (session->applyNewSettings())
            showLanguageItem(engine);
        // Before the toggle key, which would offer the previous app's text to Cứu chữ.
        session->leaveAppIfChanged();
        applyOwnTyping(engine, *session);
        if ((state & IBUS_RELEASE_MASK) == 0 && !ngosen::IBusKeyPress(keyval, keycode, state).isModifier() && session->followApp())
            showLanguageItem(engine);
        // Shown until the next key typed, not the release of the toggle key itself.
        if (session->showsNotice && (state & IBUS_RELEASE_MASK) == 0 && !ngosen::IBusKeyPress(keyval, keycode, state).isModifier() && !session->holdsConvertKey(keycode)) {
            session->host->hideNotice();
            session->showsNotice = false;
        }
        // A password is sent as typed, the way fcitx5 turns input methods off in password fields.
        if (session->host->takesPassword()) {
            session->tap = {};
            return FALSE;
        }
        notePressWhileMenuOpen(engine, *session, state);
        if (handleToggleKey(engine, *session, keyval, state))
            return TRUE;
        // A terminal password prompt gets the keys as typed, and they stay out of the typing log.
        if (session->state->passesHiddenInput()) {
            closeModeMenu(engine, *session);
            return FALSE;
        }
        if (handleModeMenu(engine, *session, keyval, keycode, state))
            return TRUE;
        // The word goes out before Enter, so the core has nothing to commit and lets Enter through
        // instead of holding it back and forwarding it, which GNOME 50.0-50.3 drop. With a status line
        // shown, Enter picks from the core's list instead, which needs the word.
        if (isPlainEnter(keyval, state) && session->host->hasPreedit() && !session->host->showsStatus())
            session->state->commitBufferForEnter();
        // Apps that send no reset on a click (XIM clients) still show the preedit, which the core would drop.
        else if (session->host->hasPreedit() && g_mouse_clicked.load(std::memory_order_acquire))
            session->state->commitBuffer();
        // The portal may name the app after focus-in, so its switches are looked up at each key.
        session->state->setVimKeys(vimModeHere(*session));
        session->state->setTeencodeOn(teencodeHere(*session));
        session->state->setAppKeptOff(appModes().find(currentApp(*session->host)) == ngosen::AppMode::Off);
        // Setting it drops a command typed so far, so only a change is passed on.
        if (const bool latex = latexHere(*session); latex != session->state->latexOn())
            session->state->setLatexOn(latex);
        ngosen::IBusKeyPress key(keyval, keycode, state);
        session->state->keyEvent(key);
        announceShorthandIfUsed();
        if (key.accepted())
            return TRUE;
        // IBus cannot change a key it lets through, so the changed key goes out on its own.
        if (const uint32_t sym = key.replacedSym()) {
            ibus_engine_forward_key_event(engine, sym, keycode, state);
            return TRUE;
        }
        return FALSE;
    }

    // What the panel was last told of each item, the same for every engine.
    std::map<std::string, std::string> shownItems;

    std::string                        looksOf(IBusProperty* item) {
        std::string looks = ibus_property_get_state(item) == PROP_STATE_CHECKED ? "+" : "-";
        // Hiding an item changes no state, and must still reach the panel.
        looks += ibus_property_get_visible(item) ? "" : "~";
        for (IBusText* text : {ibus_property_get_label(item), ibus_property_get_symbol(item)})
            looks += std::string("\n") + (text != nullptr ? ibus_text_get_text(text) : "");
        return looks;
    }

    // GNOME Shell takes the whole menu only once after the engine is chosen, then single items. It
    // rebuilds the menu on each item, so only the changed ones are sent (#28).
    void updateItems(IBusEngine* engine, IBusPropList* items, bool all) {
        for (guint i = 0; IBusProperty* item = ibus_prop_list_get(items, i); ++i) {
            std::string  looks = looksOf(item);
            std::string& shown = shownItems[ibus_property_get_key(item)];
            if (all || shown != looks) {
                ibus_engine_update_property(engine, item);
                shown = std::move(looks);
            }
            updateItems(engine, ibus_property_get_sub_props(item), all);
        }
    }

    void useUiLanguage(const ngosen::IBusSettings& settings) {
        ngosen::setUiEnglish(settings.uiLanguage == "English");
    }

    // clicked: the panel already flipped the item itself, so its state goes out even when unchanged.
    void showMenu(IBusEngine* engine, const ngosen::IBusSettings& settings, bool clicked) {
        const Session* session = sessionOf(engine);
        shownOwn               = session != nullptr ? ownTyping(*session->host) : ngosen::TypingState::OwnTyping{};
        shownAppItem           = session != nullptr && ngosen::canHaveOwnSettings(currentApp(*session->host));
        IBusPropList* menu     = ngosen::newSettingsMenu(settings, typesEnglish(), shownOwn, shownAppItem);
        g_object_ref_sink(menu);
        ibus_engine_register_properties(engine, menu);
        updateItems(engine, menu, clicked);
        g_object_unref(menu);
    }

    // The file, as settings() may still lack a click made in the middle of a word.
    void showLanguageItem(IBusEngine* engine) {
        showMenu(engine, resources().savedSettings());
    }

    // The panel shows this engine's menu, which a change from the settings window updates at once.
    IBusEngine* focusedEngine = nullptr;
    // A request from ibus-ngosen-toggle is dropped when no context has Ngó Sen as its input method.
    int enabledEngines = 0;

    // ibus-ngosen-toggle, run by a desktop shortcut, switches as the toggle key does, also with no field.
    void toggleFromCommand(const std::string& path) {
        std::error_code error;
        // Each request is a file; later events for the same one find it gone.
        if (!std::filesystem::remove(path, error))
            return;
        if (enabledEngines == 0) {
            NGOSEN_INFO("Toggle command while another input method is in use, dropped");
            return;
        }
        Session* session = focusedEngine != nullptr ? sessionOf(focusedEngine) : nullptr;
        if (session == nullptr) {
            englishOn = !englishOn;
            ngosen::saveEnglishOn(resources().paths(), englishOn);
            NGOSEN_INFO(std::string("Toggle command with no field: ") + (englishOn ? "English" : "Vietnamese"));
            return;
        }
        NGOSEN_INFO("Toggle command");
        // The shortcut's modifiers coming up must not end a tap of the toggle key and switch back.
        session->tap.armed = session->tap.pending = false;
        // Keys sent to retype while the shortcut is still held would reach the app with its modifiers.
        toggleLanguage(focusedEngine, *session, false);
    }

    void saveLogFromCommand(const std::string& request) {
        std::error_code error;
        // Each request is a file; later events for the same one find it gone.
        if (!std::filesystem::remove(request, error))
            return;
        const std::string           saved = ngosen::saveTypingLog(resources().recorder());
        const std::filesystem::path path(request);
        const std::string           suffix = path.filename().string().substr(sizeof("save-log-") - 1);
        const std::filesystem::path reply  = path.parent_path() / ("saved-log-" + suffix);
        GError*                     write  = nullptr;
        // Empty when the log could not be written; the command then says so.
        if (!g_file_set_contents_full(reply.c_str(), saved.data(), static_cast<gssize>(saved.size()), G_FILE_SET_CONTENTS_CONSISTENT, 0600, &write)) {
            NGOSEN_WARN(std::string("Cannot answer ibus-ngosen-save-log: ") + write->message);
            g_error_free(write);
        }
    }

    void showNewSettings() {
        if (focusedEngine == nullptr)
            return;
        if (Session* session = sessionOf(focusedEngine))
            session->applyNewSettings();
        // The file, not settings(): in the middle of a word the reload waits, and the menu would
        // take back a click.
        const ngosen::IBusSettings saved = resources().savedSettings();
        useUiLanguage(saved);
        showMenu(focusedEngine, saved);
        announceLearning();
    }

    void focusIn(IBusEngine* engine) {
        static bool watching = false;
        if (!watching) {
            resources().onChange(showNewSettings);
            resources().onToggleRequest(toggleFromCommand);
            resources().onSaveLogRequest(saveLogFromCommand);
            useUiLanguage(resources().savedSettings());
            // After the language, which the notice is written in.
            ngosen::announceRelease(ngosen::releaseToAnnounce(resources().paths(), NGOSEN_IBUS_VERSION));
            announceLearning();
            watching = true;
        }
        focusedEngine = engine;
        if (Session* session = sessionOf(engine)) {
            session->host->setFocus(true);
            session->applyNewSettings();
            // With use-global-engine off each field has its own engine, the toggle key may have switched
            // elsewhere, and the app may have a mode of its own.
            applyTypingMode(*session->host);
            session->state->setOwnTyping(ownTyping(*session->host));
            // Clicking where text goes is enough for the settings window to offer the app.
            resources().noteApp(currentApp(*session->host));
            // The per-field checks of Sen start over, as the fcitx5 frontend does on focus-in.
            if (realMode == ngosen::Mode::Sen)
                session->state->activate(ngosen::Mode::Sen, true);
            else
                session->state->resetAfterAppCommit(true); // the word a Sen field kept at focus out ends here
        }
        showMenu(engine, resources().settings());
    }

    void propertyActivate(IBusEngine* engine, const gchar* name, guint state) {
        if (g_strcmp0(name, ngosen::SettingsWindowItem) == 0) {
            ngosen::openSettingsWindow();
            return;
        }
        if (g_strcmp0(name, ngosen::AppSettingsItem) == 0) {
            if (const Session* session = sessionOf(engine)) {
                std::string app = currentApp(*session->host);
                // A window with no text field leaves the menu of the app before it.
                if (!ngosen::canHaveOwnSettings(app))
                    app.clear();
                NGOSEN_INFO("Open the settings of the app: " + app);
                ngosen::openAppSettings(app);
            }
            return;
        }
        if (g_strcmp0(name, ngosen::SaveTypingLogItem) == 0) {
            ngosen::saveTypingLog(resources().recorder());
            return;
        }
        if (g_strcmp0(name, ngosen::InputModeItem) == 0) {
            // GNOME Shell sends the state the item showed, so a click flips the language as the
            // toggle key does, whatever state it carries.
            if (Session* session = sessionOf(engine))
                toggleLanguage(engine, *session);
            return;
        }
        std::string key;
        std::string value;
        if (name == nullptr || !ngosen::settingForClick(name, state == PROP_STATE_CHECKED, resources().savedSettings(), key, value))
            return;
        ngosen::IBusSettings saved;
        // A failed write shows the old state again, so the menu never claims a setting that is not saved.
        showMenu(engine, resources().saveSetting(key, value, saved) ? saved : resources().savedSettings(), true);
    }

    // IBus never tells an engine that a context went away, so the longest unused one makes room.
    constexpr size_t KeptContexts = 64;

    struct KeptSwitches {
        std::array<bool, 3> here{};
        uint64_t            lastUse = 0;
    };

    // Shared by every engine: a context that gets focus back may be served by another app's engine.
    std::map<std::string, KeptSwitches> keptHere;
    uint64_t                            keptUses = 0;

    void                                keepFor(const std::string& context, const std::array<bool, 3>& here) {
        if (keptHere.count(context) == 0 && keptHere.size() >= KeptContexts) {
            const auto oldest = std::min_element(keptHere.begin(), keptHere.end(), [](const auto& a, const auto& b) { return a.second.lastUse < b.second.lastUse; });
            keptHere.erase(oldest);
        }
        keptHere[context] = {here, ++keptUses};
    }

    // GNOME Shell uses one input context for every app it relays, so there a choice ends with the focus.
    void keepFieldSwitches(Session& session) {
        const std::array<bool, 3> here = {session.vimHere, session.teencodeHere, session.latexHere};
        if (!session.context.empty() && session.host->client() != "gnome-shell") {
            if (here == std::array<bool, 3>{})
                keptHere.erase(session.context);
            else
                keepFor(session.context, here);
        }
        session.context.clear();
        session.vimHere      = false;
        session.teencodeHere = false;
        session.latexHere    = false;
    }

    void restoreFieldSwitches(Session& session, const std::string& context) {
        session.context = context;
        const auto kept = keptHere.find(context);
        if (kept == keptHere.end() || session.host->client() == "gnome-shell")
            return;
        session.vimHere      = kept->second.here[0];
        session.teencodeHere = kept->second.here[1];
        session.latexHere    = kept->second.here[2];
    }

    void focusOut(IBusEngine* engine) {
        if (focusedEngine == engine)
            focusedEngine = nullptr;
        Session* session = sessionOf(engine);
        if (session == nullptr)
            return;
        session->tap = {};
        stopTimer(session->resetTimer);
        keepFieldSwitches(*session);
        closeModeMenu(engine, *session);
        // ibus-daemon keeps the last line it got and shows it again in the next field.
        session->host->hideNotice();
        session->showsNotice = false;
        // As in fcitx5, Sen keeps the word until focus in tells a bounce: Chrome refocuses some fields after each edit.
        if (realMode == ngosen::Mode::Sen)
            session->state->deactivate(true);
        else
            session->state->resetAfterAppCommit(true);
        session->state->forgetKeysWhileOff();
        session->host->setFocus(false);
        session->host->forgetReportedText();
    }

    void focusInId(IBusEngine* engine, const gchar* objectPath, const gchar* client) {
        const std::string name = client != nullptr ? client : "";
        if (name != ngosen::FakeClient)
            lastClient = name;
        if (Session* session = sessionOf(engine)) {
            session->host->setClient(name);
            restoreFieldSwitches(*session, objectPath != nullptr ? objectPath : "");
        }
        NGOSEN_INFO("Focus in: " + name);
        focusIn(engine);
    }

    void focusOutId(IBusEngine* engine, const gchar* /*objectPath*/) {
        focusOut(engine);
    }

    void reset(IBusEngine* engine) {
        Session* session = sessionOf(engine);
        if (session == nullptr)
            return;
        closeModeMenu(engine, *session);
        session->state->fieldResetWhileOff();
        // GNOME Shell resets right before each focus out, which then decides on the word instead.
        stopTimer(session->resetTimer);
        session->resetTimer = g_timeout_add(ResetBeforeFocusOutMs, resetNow, engine);
    }

    void enable(IBusEngine* engine) {
        IBUS_ENGINE_CLASS(ngosen_engine_parent_class)->enable(engine);
        if (Session* session = sessionOf(engine); session != nullptr && !session->enabled) {
            session->enabled = true;
            ++enabledEngines;
        }
    }

    void disable(IBusEngine* engine) {
        if (Session* session = sessionOf(engine); session != nullptr && session->enabled) {
            session->enabled = false;
            --enabledEngines;
        }
        focusOut(engine);
    }

    void setSurroundingText(IBusEngine* engine, IBusText* text, guint cursor, guint anchor) {
        IBUS_ENGINE_CLASS(ngosen_engine_parent_class)->set_surrounding_text(engine, text, cursor, anchor);
        if (Session* session = sessionOf(engine)) {
            const bool seenClick = g_mouse_clicked.load(std::memory_order_acquire);
            const bool quietMenu = session->menuOpen && g_get_monotonic_time() - session->menuQuietSince >= MenuEchoUs;
            session->host->setReportedText(ibus_text_get_text(text), cursor, anchor);
            session->state->surroundingUpdated();
            // The caret moving with no edit is the only sign of a click the app gives on Wayland.
            if (!seenClick && g_mouse_clicked.load(std::memory_order_acquire))
                closeModeMenu(engine, *session);
            // Some apps report just before each key, so a key that follows keeps the menu.
            else if (quietMenu)
                pointerClicked(engine, *session);
        }
    }

    void setContentType(IBusEngine* engine, guint purpose, guint hints) {
        IBUS_ENGINE_CLASS(ngosen_engine_parent_class)->set_content_type(engine, purpose, hints);
        NGOSEN_DEBUG("Content type: purpose " + std::to_string(purpose) + ", hints " + std::to_string(hints));
        if (Session* session = sessionOf(engine))
            session->host->setContentType(purpose, hints);
    }

    void destroy(IBusObject* object) {
        auto* self = reinterpret_cast<NgoSenEngine*>(object);
        if (focusedEngine == &self->parent)
            focusedEngine = nullptr;
        if (self->session != nullptr) {
            if (self->session->enabled)
                --enabledEngines;
            stopTimer(self->session->menuTimer);
            stopTimer(self->session->clickTimer);
            stopTimer(self->session->resetTimer);
        }
        delete self->session;
        self->session = nullptr;
        IBUS_OBJECT_CLASS(ngosen_engine_parent_class)->destroy(object);
    }

    // The panel's clicks go to the mode menu while it is open, otherwise to the candidates.
    void candidateClicked(IBusEngine* engine, guint index, guint /*button*/, guint /*state*/) {
        Session* session = sessionOf(engine);
        if (session == nullptr)
            return;
        if (!session->menuOpen) {
            // The panel may still show the offer of the app GNOME Shell left.
            if (!session->leaveAppIfChanged())
                session->host->clickCandidate(index);
            return;
        }
        const auto items = menuItems(*session);
        if (index < items.size())
            pickMode(engine, *session, items[index]);
    }

    // Only the menu follows the panel's arrows: the core pages its candidates by key and keeps the page
    // number under them, which an arrow handled here would leave behind.
    void moveCursor(IBusEngine* engine, int step) {
        Session* session = sessionOf(engine);
        if (session != nullptr && session->menuOpen)
            moveMenuCursor(engine, *session, step);
    }

    void cursorUp(IBusEngine* engine) {
        moveCursor(engine, -1);
    }

    void cursorDown(IBusEngine* engine) {
        moveCursor(engine, 1);
    }

    // The factory's own engines never get focus_in_id, which names the app. GNOME Shell sends the text
    // around the cursor only after a request, which active-surrounding-text makes IBus send on each focus-in.
    IBusEngine* createEngine(IBusFactory* factory, const gchar* name, gpointer /*data*/) {
        static guint id     = 0;
        gchar*       path   = g_strdup_printf("/org/freedesktop/IBus/Engine/NgoSen/%u", ++id);
        auto*        engine = IBUS_ENGINE(g_object_new(ngosen_engine_get_type(), "engine-name", name, "object-path", path, "connection",
                                                       ibus_service_get_connection(IBUS_SERVICE(factory)), "has-focus-id", TRUE, "active-surrounding-text", TRUE, nullptr));
        g_free(path);
        return engine;
    }

} // namespace

static void ngosen_engine_class_init(NgoSenEngineClass* klass) {
    auto* engineClass                 = IBUS_ENGINE_CLASS(klass);
    engineClass->process_key_event    = processKeyEvent;
    engineClass->focus_in             = focusIn;
    engineClass->focus_out            = focusOut;
    engineClass->reset                = reset;
    engineClass->enable               = enable;
    engineClass->disable              = disable;
    engineClass->set_surrounding_text = setSurroundingText;
    engineClass->set_content_type     = setContentType;
    engineClass->focus_in_id          = focusInId;
    engineClass->focus_out_id         = focusOutId;
    engineClass->property_activate    = propertyActivate;
    engineClass->candidate_clicked    = candidateClicked;
    engineClass->cursor_up            = cursorUp;
    engineClass->cursor_down          = cursorDown;
    IBUS_OBJECT_CLASS(klass)->destroy = destroy;
}

static void ngosen_engine_init(NgoSenEngine* self) {
    auto  host          = std::make_unique<ngosen::IBusHost>(IBUS_ENGINE(self));
    auto* session       = new Session;
    session->host       = host.get();
    session->state      = std::make_unique<ngosen::TypingState>(&resources(), std::move(host));
    session->generation = resources().generation();
    // A settings change seen by no engine yet still reaches the new one.
    applyTypingMode(*session->host);
    self->session = session;
    ++enabledEngines;
}

namespace ngosen {

    void addEngine(IBusFactory* factory) {
        englishOn = readEnglishOn(resources().paths());
        realMode  = englishOn ? ngosen::Mode::Off : sharedVietnameseMode();
        ibus_factory_add_engine(factory, "ngosen", ngosen_engine_get_type());
        g_signal_connect(factory, "create-engine", G_CALLBACK(createEngine), nullptr);
    }

    std::thread watchClicks(const std::atomic<bool>& stop) {
        // On Wayland Xwayland still reports clicks on X11 windows, where XIM clients send no reset on a
        // click, so the watcher runs there too, as in the fcitx5 edition.
        return std::thread([&stop] {
            clicksWatched.store(true, std::memory_order_release);
            const auto clicked = [] {
                needEngineReset.store(true, std::memory_order_release);
                g_mouse_clicked.store(true, std::memory_order_release);
                const unsigned click = clicksSeen.fetch_add(1, std::memory_order_acq_rel) + 1;
                g_idle_add(
                    [](gpointer data) -> gboolean {
                        Session* session = focusedEngine != nullptr ? sessionOf(focusedEngine) : nullptr;
                        if (session != nullptr && GPOINTER_TO_UINT(data) > session->menuClicks)
                            pointerClicked(focusedEngine, *session);
                        return G_SOURCE_REMOVE;
                    },
                    GUINT_TO_POINTER(click));
            };
            // Xwayland's primary selection also carries what Wayland apps select, which no X11 window owns.
            watchX11PointerClicks(stop, clicked, isWaylandSession() ? nullptr : &x11Selection, &x11PressesTold);
            clicksWatched.store(false, std::memory_order_release);
        });
    }

} // namespace ngosen
