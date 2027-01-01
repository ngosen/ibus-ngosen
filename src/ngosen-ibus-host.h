/*
 * SPDX-FileCopyrightText: 2026 Ngó Sen contributors
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#pragma once

#include "ngosen-clock.h"
#include "ngosen-host.h"
#include "ngosen-key.h"
#include "ngosen-pointer.h"

#include <atomic>
#include <functional>
#include <ibus.h>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace ngosen {
    struct CandidatePage {
        int  total    = 0;
        int  page     = 0;
        int  pageSize = 0;
        int  cursor   = -1;
        bool hasNext  = false;
        bool hasPrev  = false;
    };

    // Set while the X server reports mouse clicks to the engine, so a reset is not all that tells one.
    extern std::atomic<bool> clicksWatched;
    // Set while every press on an X11 window reaches the engine, which a tap on a touch screen ends.
    extern std::atomic<bool> x11PressesTold;
    // What was last selected in the focused X11 window, for apps that report no text.
    extern X11Selection x11Selection;

    // The client name IBus gives its own context, which has the focus while no field does, such as
    // while the tray or top bar menu is open.
    constexpr const char* FakeClient = "fake";

    // The micro version of the IBus 1.5 library in use, from the file it was loaded from; 0 when unknown.
    int  ibusMicroVersion(const std::string& libraryPath);
    void setIBusMicroVersionForTest(int version);

    // The program a client types for: GNOME Shell relays every app under its own name.
    std::string programOf(const std::string& client);
    // Label and text of each candidate: the "1.", "2."... the core numbers a list with, or no label.
    std::vector<std::pair<std::string, std::string>> splitCandidateNumbers(const std::vector<std::string>& candidates);

    // The field as the IBus engine sees it. IBus tells the engine about the field piece by piece;
    // the engine passes each piece on.
    class IBusHost final : public Host {
      public:
        explicit IBusHost(IBusEngine* engine) : engine_(engine) {}

        void setFocus(bool focus) {
            focus_ = focus;
            if (focus)
                focus_in_us_ = monotonicUs();
        }
        void setDirectTyping(bool on) {
            direct_ = on;
        }
        // GNOME Shell keeps one input context for every field, so the next field starts with no text.
        void forgetReportedText() {
            reported_ = Surrounding();
        }
        void               setClient(std::string client);
        const std::string& client() const {
            return client_;
        }
        bool inFakeContext() const {
            return client_ == FakeClient;
        }
        void setContentType(guint purpose, guint hints) {
            purpose_ = purpose;
            hints_   = hints;
        }
        // A backspace this host sent to the window itself, now back through ibus-x11.
        bool sentByUs(guint sym, guint state) const;
        // Not a field marked private: Chrome marks every field of an incognito window that way.
        bool takesPassword() const {
            return purpose_ == IBUS_INPUT_PURPOSE_PASSWORD || purpose_ == IBUS_INPUT_PURPOSE_PIN;
        }
        bool hasPreedit() const {
            return !preedit_.empty();
        }
        // The core shows a status line only while it tells the user what keys such as Enter do.
        bool showsStatus() const {
            return !status_.empty();
        }
        void                       setReportedText(const gchar* text, guint cursor, guint anchor);

        void                       commitText(const std::string& text) override;
        void                       forwardKey(EditKey key, bool release, uint32_t time) override;
        void                       forwardKeyPress(uint32_t sym, uint32_t states, uint32_t code, bool release, uint32_t time) override;
        void                       deleteSurrounding(int offset, unsigned int size) override;
        bool                       pressSystemKeys(int count) override;

        Surrounding                surrounding() const override;
        Field                      field() const override;
        bool                       hasFocus() const override;
        std::optional<std::string> takeSelection() override;
        std::string                primarySelection() const override;

        void                       showPreedit(const std::string& text, bool underline) override;
        void                       clearPreedit() override;
        void                       resetPanel() override;
        void                       refreshPreedit() override;
        void                       refreshPanel() override;

        void                       showCandidates(const std::vector<std::string>& labels, int pageSize, std::function<void(size_t)> onPick) override;
        void                       hideCandidates() override;
        void                       setStatus(const std::string& text) override;
        std::string                translate(const char* text) const override;

        std::unique_ptr<Timer>     startTimer(uint64_t deadlineUs, uint64_t accuracyUs, std::function<bool(Timer&)> onTime) override;

        std::string                keyText(uint32_t sym) const override;

        // The mode menu shares the lookup table; while it is open the candidates wait behind it, and its
        // title takes the line under the preedit.
        void setMenuOpen(bool open, const std::string& title = {});
        // A short notice on the line under the preedit, which a status line from the core takes over.
        void showNotice(const std::string& text);
        void hideNotice();
        // From the panel: a click on a candidate of the page shown.
        void clickCandidate(guint indexInPage);
        // The page of candidates the panel shows, which a click picks from.
        std::optional<CandidatePage> candidates() const;
        void                         highlightCandidate(int index);
        void                         nextCandidatePage();
        void                         prevCandidatePage();
        void                         pickCandidate(int index);

        bool                         throughShell() const;
        // A click that moves the cursor reaches the engine through the click watcher.
        bool seesCursorMoves() const;
        // Steam behind an ibus-x11 that drops letters committed alone; whole words get through.
        bool losesLetters() const {
            return losesLetters_;
        }
        // Typing straight in with forwarded keys, not through GNOME Shell.
        bool typesWithKeys() const;

      private:
        struct CandidateList {
            std::vector<std::string>    labels;
            int                         pageSize = 1;
            int                         cursor   = 0;
            std::function<void(size_t)> onPick;
        };

        bool                         reportsText() const;
        void                         showTable();
        void                         showAuxiliary();

        IBusEngine*                  engine_;
        bool                         focus_       = false;
        uint64_t                     focus_in_us_ = 0;
        bool                         direct_      = false;
        guint                        purpose_     = IBUS_INPUT_PURPOSE_FREE_FORM;
        guint                        hints_       = IBUS_INPUT_HINT_NONE;
        std::string                  client_;
        std::string                  windowClass_;
        bool                         losesLetters_  = false;
        bool                         newerKeysOnly_ = false;
        Surrounding                  reported_;
        std::string                  preedit_;
        std::string                  status_;
        std::string                  notice_;
        std::string                  menuTitle_;
        std::optional<CandidateList> list_;
        bool                         tableShown_ = false;
        bool                         tableDirty_ = false;
        bool                         menuOpen_   = false;
    };

    class IBusKeyPress final : public KeyPress {
      public:
        IBusKeyPress(guint keyval, guint keycode, guint state) : sym_(keyval), appSym_(keyval), code_(keycode), state_(state) {}

        uint32_t    sym() const override;
        uint32_t    states() const override;
        bool        isRelease() const override;
        bool        isModifier() const override;
        bool        isBareShift() const override;
        uint32_t    code() const override;
        uint32_t    time() const override;
        bool        hasModifier() const override;
        bool        isCursorMove() const override;
        std::string name() const override;
        void        replaceSym(uint32_t sym) override;
        void        accept() override;
        bool        accepted() const override;

        // The symbol the app should get instead of the one pressed, or 0 when unchanged.
        uint32_t replacedSym() const {
            return appSym_ != sym_ ? appSym_ : 0;
        }

      private:
        uint32_t sym_;
        uint32_t appSym_;
        uint32_t code_;
        uint32_t state_;
        bool     accepted_ = false;
    };

} // namespace ngosen
