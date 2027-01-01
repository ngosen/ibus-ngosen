# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The "What's new & tips" page: recent features and typing tips, each with a way to its setting.

FEATURES is the one list to update before a feature release. A target names what the button
shows: ("setting", key) for a setting row, ("page", name) for a whole page, or None. A feature
may also have a link, (label, url), for a button that opens a web page.
"""

import random

from gi.repository import Adw, Gtk

from .i18n import N_, _

# Newest release first. A release with no entry gets no section.
FEATURES = [
    {
        "version": "1.17",
        "title": N_("BiAn, a way to type with fewer keys"),
        "how": N_(
            "About a third fewer keys than Telex, but the keys have to be learned. Choose BiAn as the"
            " input method: a BiAn page appears with its levels and a link to the lessons."
        ),
        "example": "vvtj → việt",
        "target": ("setting", "InputMethod"),
    },
    {
        "version": "1.16",
        "title": N_("Typing settings for each app"),
        "how": N_(
            "The Per app page sets how you type in each app, its input method and charset"
            " included. Changes take effect right away, and you can undo them."
        ),
        "example": "VNI + TCVN3 (ABC)",
        "target": ("page", "per-app"),
    },
    {
        "version": "1.15",
        "title": N_("Messages of several lines"),
        "how": N_(
            "On the Quick typing page, “Multi-line templates…” saves a message of up to 2,000 characters"
            " as one macro."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.15",
        "title": N_("Words it learned, one by one"),
        "how": N_(
            "The Learned words page lists the new words Đoán dấu picked up, so you can forget"
            " one. Add words of your own there, or save everything to a file."
        ),
        "example": "",
        "target": ("page", "learned"),
    },
    {
        "version": "1.15",
        "title": N_("Tap Shift again to switch back"),
        "how": N_(
            "With Ctrl+Shift as the switch key, hold Ctrl and tap Shift as often as you like:"
            " each tap switches between Vietnamese and English."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.15",
        "title": N_("Test an app, set up Steam"),
        "how": N_(
            "On the Check my machine page, Test an app tells whether an app takes your typing"
            " right, and Set up Steam lets you type Vietnamese in Steam."
        ),
        "example": "",
        "target": ("page", "check"),
    },
    {
        "version": "1.14",
        "title": N_("Typing is gives í"),
        "how": N_(
            "In Telex, is and if on their own now give í and ì. After an English word they stay"
            " English. To get English first again, turn on “Prefer English words with the same"
            " keys”."
        ),
        "example": "em is → em í",
        "target": ("setting", "PreferEnglish"),
    },
    {
        "version": "1.14",
        "title": N_("Long text converts whole"),
        "how": N_(
            "When you convert a long selection, Ngó Sen may ask first: press the convert key"
            " again and the whole text is converted."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.13",
        "title": N_("A macro for English, Vietnamese or both"),
        "how": N_(
            "On the Quick typing page, “Use when” sets each macro to expand while you type English,"
            " Vietnamese or both. Macro files saved by EVKey can be added too."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.13",
        "title": N_("Go back and fix a word"),
        "how": N_(
            "Delete the space, or the words after it, and type on: marks and vowels change as if you had"
            " never left the word. Going back past one space needs an app that lets Ngó Sen read the text."
        ),
        "example": "đây + s → đấy",
        "target": None,
    },
    {
        "version": "1.13",
        "title": N_("One key from ông to ưng"),
        "how": N_(
            "Type w (Telex) or 7 (VNI) on a word with ông or ôc and it takes ưng or ưc, with its tone kept."
            " No need to delete the vowel first."
        ),
        "example": "công → cưng",
        "target": None,
    },
    {
        "version": "1.13",
        "title": N_("Capitals by sentence or by line"),
        "how": N_(
            "Capitals after a full stop and at the start of a line are two settings again. If you had them"
            " on, both stay on. Fields an app marks as email get no capital."
        ),
        "example": "",
        "target": ("setting", "CapitalizeStartOfText"),
    },
    {
        "version": "1.12",
        "title": N_("Hỏi and ngã put right"),
        "how": N_(
            "Words with hỏi written for ngã, or ngã for hỏi, are fixed at the space. Backspace right after gives"
            " back what you typed. It is on for everyone; words you added to the dictionary stay."
        ),
        "example": "chổ → chỗ",
        "target": ("setting", "FixMisspellings"),
    },
    {
        "version": "1.12",
        "title": N_("English without switching"),
        "how": N_(
            "Common English words and names whose keys also make a Vietnamese word stay as typed, such as is,"
            " now, virus, or Mary inside a sentence. For í or nơ, delete the last key and type it again."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.12",
        "title": N_("Learned words on their own page"),
        "how": N_(
            "See, forget, save and import the words Ngó Sen learned from your typing. The settings that were on"
            " the Typing page work as before."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.11",
        "title": N_("A simpler settings window"),
        "how": N_(
            "The window now has seven pages, as in the fcitx5 edition. Typing starts by saying whether"
            " Ngó Sen is running, then fixing mistyped words and learning; Quick typing holds macros,"
            " chat abbreviations and short typing; the rest of Advanced, Đoán dấu included, sits in"
            " groups you open when you need them. Your settings stay as they were, apart from a few"
            " options that were removed."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.11",
        "title": N_("Short typing"),
        "how": N_(
            "A new group on the Quick typing page, with two settings that are both off, for Telex and"
            " VNI. khoog (VNI kho6g) gives không, and zi gives đi. A few English words change too,"
            " such as log to long. If you turned them on in the fcitx5 edition, they come along."
        ),
        "example": "ah → anh",
        "target": ("setting", "ShortFinals"),
    },
    {
        "version": "1.11",
        "title": N_("Fixed top bar and ` menus"),
        "how": N_(
            "The top bar menu always shows the same items, as in the fcitx5 edition. The ` menu"
            " has fixed keys: 1, q and e for the typing modes, then t, v and l for the extras you show"
            " on the Advanced page."
        ),
        "example": "",
        "target": ("setting", "ShowModeTeencode"),
    },
    {
        "version": "1.11",
        "title": N_("Backups from Windows"),
        "how": N_(
            "Restore… also takes a backup made by Ngó Sen for Windows: settings, macros and your own"
            " words, which join the dictionary you have. Backups now also keep the chat abbreviations"
            " you turned off, such as ko."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.11",
        "title": N_("Macros in English too"),
        "how": N_(
            "On new installs, macros also expand while you type English, except in terminals, code"
            " editors such as VS Code and apps set to Off in the ` menu. If you already use Ngó Sen,"
            " your choice stays."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.11",
        "title": N_("No more emoji and word suggestions"),
        "how": N_(
            "Ngó Sen no longer suggests emoji, words or phrases, and Đoán dấu no longer has its list"
            " of sayings. For emoji, use your desktop's emoji picker, or add macros for the ones you"
            " use often."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.10",
        "title": N_("Ngó Sen for Windows"),
        "how": N_(
            "Ngó Sen now runs on Windows 10 (1903 or later) and Windows 11, 64-bit, with the same typing"
            " core as here. It types through the Text Services Framework, the input method system built"
            " into Windows. Download it at ngosen.github.io/ngo-sen-cho-windows."
        ),
        "example": "",
        "target": None,
        "link": (N_("Open the Windows page"), "https://ngosen.github.io/ngo-sen-cho-windows/"),
    },
    {
        "version": "1.10",
        "title": N_("A dot after V for old charsets"),
        "how": N_(
            "Type Vietnamese with an older encoding such as TCVN3 or VNI to see V• instead of V in the"
            " top bar, so text that would come out garbled is noticed before you type it. English and"
            " decomposed Unicode show the usual letter."
        ),
        "example": "V → V•",
        "target": ("setting", "OutputCharset"),
    },
    {
        "version": "1.10",
        "title": N_("LaTeX symbols"),
        "how": N_(
            "Turn on LaTeX symbols for an app from the ` menu, then type a LaTeX command and press"
            " Space, or wrap it in $: \\alpha gives α, $\\leq$ gives ≤, \\mathcal{H} gives ℋ and"
            " \\tilde{G} gives G̃. It is off by default, so apps where you write LaTeX itself keep"
            " what you type. It works in apps that let Ngó Sen read the text in the field."
        ),
        "example": "\\alpha → α",
        "target": ("setting", "ShowModeLatex"),
    },
    {
        "version": "1.10",
        "title": N_("Modes in Advanced"),
        "how": N_(
            "Open Advanced in Settings to set the key that opens the ` menu and to choose the extras it"
            " lists after the typing modes. Each extra is turned on for an app on its own."
        ),
        "example": "",
        "target": ("setting", "ModeMenuKey"),
    },
    {
        "version": "1.10",
        "title": N_("Capitals leave terminal commands alone"),
        "how": N_(
            "Capitalize the start of a sentence or line now leaves commands typed in a terminal as"
            " they are."
        ),
        "example": "ban. tooi → ban. Tôi",
        "target": ("setting", "AutoCapitalizeAfterPunctuation"),
    },
    {
        "version": "1.10",
        "title": N_("Backspace after Space in Preedit"),
        "how": N_(
            "In Preedit on GNOME, Backspace right after Space brings the word back underlined in"
            " LibreOffice Writer and Firefox, instead of deleting only the space."
        ),
        "example": "chao, Space, Backspace, f → chào",
        "target": ("setting", "DirectTyping"),
    },
    {
        "version": "1.10",
        "title": N_("Fewer wrong fixes"),
        "how": N_(
            "Fixing mistyped words keeps app names such as zalo and ibus, chat words such as kk and"
            " vcl, and names such as cô An as typed. Chat abbreviations add onl, đh, ktx and stk."
        ),
        "example": "",
        "target": ("setting", "FixTypos"),
    },
    {
        "version": "1.9",
        "title": N_("Macros with symbols"),
        "how": N_(
            "On the Quick typing page, a macro key can be keyboard symbols, such as >= for ≥ or +- for ±, or"
            " symbols mixed with letters, such as g.h for GitHub. Type it at the start of a word and press"
            " Space. It works in apps that let Ngó Sen read the text"
            " in the field, which is most apps; terminals and password fields keep what you typed."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.9",
        "title": N_("Learning runs on its own"),
        "how": N_(
            "With Đoán dấu and Fix mistyped words both off, Ngó Sen keeps the words you type with marks"
            " on this computer and leaves everything as typed. This helps it add marks and fix typos more"
            " accurately when you turn those settings on. The “Learn from what you type” switch is on the"
            " Typing page."
        ),
        "example": "",
        "target": ("setting", "LearnDiacritics"),
    },
    {
        "version": "1.8",
        "title": N_("Import and export macros"),
        "how": N_(
            "On the Quick typing page, click “Add…” to bring your macros from Unikey, EVKey or"
            " ibus-bamboo, or “Save…” to save a file all three can open. If the file gives a"
            " shortcut different text, Ngó Sen keeps yours unless you choose “Use the File's Text”."
            " Click “Undo” to restore the previous list."
        ),
        "example": "",
        "target": ("page", "macros"),
    },
    {
        "version": "1.8",
        "title": N_("Keep a chat abbreviation as typed"),
        "how": N_(
            "Backspace right after a chat abbreviation gives back what you typed that once. To keep"
            " one as typed for good, turn its switch off in the list on the Quick typing page."
        ),
        "example": "ko → ko",
        "target": ("page", "macros"),
    },
    {
        "version": "1.7",
        "title": N_("Marks for words typed without them"),
        "how": N_(
            "Type without marks and Ngó Sen adds them when you press Space, and it learns the words "
            "you type, sharing what it learned with the fcitx5 edition. It is off by default, as it "
            "also changes words meant without marks; turn it on on the Advanced page. Fixing "
            "slipped keys, such as xem phmi to xem phim, has a switch of its own on the Typing page."
        ),
        "example": "toi di hoc → toi đi học",
        "target": ("setting", "GuessDiacritics"),
    },
    {
        "version": "1.7",
        "title": N_("Chat abbreviations"),
        "how": N_(
            "Common chat abbreviations become full words when you press Space. Press Backspace "
            "right after the Space to get back what you typed."
        ),
        "example": "ko → không",
        "target": ("setting", "ChatShorthand"),
    },
    {
        "version": "1.7",
        "title": N_("See what each app has of its own"),
        "how": N_(
            "The Per app page lists the mode picked for each app and its other settings, with a "
            "button to take each one off."
        ),
        "example": "",
        "target": ("page", "per-app"),
    },
    {
        "version": "1.6",
        "title": N_("Change a tone in Preedit"),
        "how": N_(
            "In Preedit, select a typed word and press a tone key: the word comes back underlined "
            "with the new tone, as in Sen. Press the key again to keep it as typed. This works in "
            "GTK 4 apps and Chrome."
        ),
        "example": "tiềng + s → tiếng",
        "target": ("setting", "RetoneSelection"),
    },
    {
        "version": "1.6",
        "title": N_("Convert selected text on KDE"),
        "how": N_(
            "On KDE Plasma, Sway and Hyprland, select text in a GTK 3 app or Firefox and press the "
            "convert hotkey to change its charset, as on GNOME."
        ),
        "example": "",
        "target": ("page", "convert"),
    },
    {
        "version": "1.6",
        "title": N_("Help from an AI assistant"),
        "how": N_(
            "When typing goes wrong, the ibus-ngosen-check command prints Check my machine in a "
            "terminal and ibus-ngosen-save-log saves the typing log, so an AI assistant can read "
            "them with you. Neither changes your settings."
        ),
        "example": "",
        "target": ("page", "check"),
    },
    {
        "version": "1.5",
        "title": N_("One switch for every app"),
        "how": N_(
            "The switch key now changes all apps at once, as in UniKey. Apps set to OFF stay in "
            "English; the switch key there opens the ` menu to pick Sen or Preedit. For the old "
            "behavior, choose Each app under Switch Applies To on the Advanced page."
        ),
        "example": "",
        "target": ("setting", "ToggleScope"),
    },
    {
        "version": "1.5",
        "title": N_("Convert selected text"),
        "how": N_(
            "Select text typed in TCVN3, VNI or another charset and press the convert hotkey to "
            "change it to the charset you chose. Set the hotkey on the Convert page, which also "
            "converts text pasted into it."
        ),
        "example": "",
        "target": ("page", "convert"),
    },
    {
        "version": "1.5",
        "title": N_("Drawn-out letters"),
        "how": N_(
            "Repeat the last letter of a marked word and it repeats plain, instead of bringing back "
            "the keys you typed; the mark stays on the first one. English words such as besttt stay "
            "as typed."
        ),
        "example": "afaaa → àaaa, ddusngggg → đúngggg",
        "target": None,
    },
    {
        "version": "1.5",
        "title": N_("Teencode for chosen apps"),
        "how": N_(
            "Turn teencode on for one app with t in the ` menu. Words like zậy, đag "
            "and nhưg then keep their marks. It is off by default."
        ),
        "example": "nhuwgx → nhữg",
        "target": ("setting", "ShowModeTeencode"),
    },
    {
        "version": "1.5",
        "title": N_("A command for your own shortcut"),
        "how": N_(
            "Bind the ibus-ngosen-toggle command to a desktop shortcut to switch between English "
            "and Vietnamese, even when no text field has focus."
        ),
        "example": "",
        "target": None,
    },
    {
        "version": "1.4",
        "title": N_("Extra keys after a word"),
        "how": N_(
            "A key that does not fit the word no longer undoes its marks. Space then drops the "
            "extra keys, or splits them off when they make a word; BackSpace right after brings "
            "back what you typed."
        ),
        "example": "dduowjcd → được, coongty → công ty",
        "target": None,
    },
    {
        "version": "1.4",
        "title": N_("g for ng"),
        "how": N_(
            "After a word that already has its marks, a final g becomes ng when you press Space."
        ),
        "example": "nhuwg → nhưng, khoog → không",
        "target": None,
    },
    {
        "version": "1.3",
        "title": N_("Vim mode"),
        "how": N_(
            "Turn on Vim mode for an app from the ` menu: Vim commands after Esc go through as "
            "typed, and the first word after entering insert mode gets its marks. For nvim, "
            "Claude Code and the Vim plugins of Obsidian and JetBrains IDEs."
        ),
        "example": "",
        "target": ("setting", "ShowModeVim"),
    },
    {
        "version": "1.3",
        "title": N_("Commands and paths"),
        "how": N_(
            "A word that starts with / at the start of a line or after a space stays as typed, "
            "for chat commands and paths in a terminal."
        ),
        "example": "/cost, cd /usr/share",
        "target": None,
    },
    {
        "version": "1.3",
        "title": N_("Forgotten circumflex or horn"),
        "how": N_(
            "In Telex, a word typed without its circumflex or horn still comes out right where "
            "the vowel always takes one."
        ),
        "example": "tienf → tiền, Nguyenx → Nguyễn",
        "target": None,
    },
    {
        "version": "1.3",
        "title": N_("More place and people names"),
        "how": N_(
            "Names such as plông, Mnông and Đakrông now type instead of turning back into the "
            "keys you typed."
        ),
        "example": "ddakroong → đakrông",
        "target": None,
    },
    {
        "version": "1.3",
        "title": N_("English/Vietnamese per app"),
        "how": N_(
            "Ctrl+Shift and OFF in the ` menu now apply to the app in use only; an app you never "
            "switched follows your last switch."
        ),
        "example": "",
        "target": ("setting", "ToggleKey"),
    },
    {
        "version": "1.3",
        "title": N_("Search settings"),
        "how": N_("Type in the field above the page list to find a setting; Ctrl+F gets there."),
        "example": "",
        "target": None,
    },
    {
        "version": "1.2",
        "title": N_("Type with Sen"),
        "how": N_(
            "Text goes straight into the field instead of an underlined word. Press ` to pick the "
            "underline for one app."
        ),
        "example": "",
        "target": ("setting", "DirectTyping"),
    },
    {
        "version": "1.2",
        "title": N_("Cứu chữ"),
        "how": N_(
            "Forgot to switch Vietnamese on? Press the English/Vietnamese key and the word is "
            "fixed; Tab or Esc gives back what you typed."
        ),
        "example": "vieetj → việt",
        "target": ("setting", "RetypeAfterSwitch"),
    },
    {
        "version": "1.2",
        "title": N_("Cứu dấu"),
        "how": N_(
            "Click right after a word and type a tone key to change its tone mark; Tab or Esc "
            "gives it back."
        ),
        "example": "chao + f → chào",
        "target": ("setting", "RetoneSelection"),
    },
    {
        "version": "1.2",
        "title": N_("The Check page"),
        "how": N_(
            "Shows what keeps Vietnamese typing from working on this machine, with a button to fix "
            "each item."
        ),
        "example": "",
        "target": ("page", "check"),
    },
]

TIPS = [
    {
        "text": N_("Press ` to pick Sen, Preedit or OFF for the app in use."),
        "target": ("setting", "ModeMenuKey"),
    },
    {
        "text": N_("Tap Ctrl alone to keep the word as typed: tunx, Ctrl, Space keeps tũn."),
        "target": ("setting", "LockWordModifier"),
    },
    {
        "text": N_("A macro ko → không also types Không when you type Ko."),
        "target": ("page", "macros"),
    },
    {
        "text": N_("] types ư and [ types ơ, so ch]a gives chưa. Off by default."),
        "target": ("setting", "BracketTransform"),
    },
    {
        "text": N_("Space twice types a period. Off by default."),
        "target": ("setting", "DoubleSpaceToPeriod"),
    },
    {
        "text": N_("-- types an em dash (—). Off by default."),
        "target": ("setting", "DoubleHyphenToEmDash"),
    },
    {
        "text": N_("A capital letter after . ! ? and Enter. Off by default."),
        "target": ("setting", "AutoCapitalizeAfterPunctuation"),
    },
    {
        "text": N_("$DATE and $TIME in a macro type today's date and time: hn → Hôm nay $DATE."),
        "target": ("page", "macros"),
    },
    {
        "text": N_("Typing wrong in some app? The Check page says why."),
        "target": ("page", "check"),
    },
    {
        # Steam passes no keys to the input method unless LC_CTYPE is a CJK one such as zh_CN.
        "text": N_(
            "Steam types plain letters? The Check page can set it up; its menus keep your language."
        ),
        "target": ("page", "check"),
    },
    {
        "text": N_(
            "“Save typing log” in the top bar menu records what you type, to attach to a bug "
            "report."
        ),
        "target": None,
    },
    {
        "text": N_(
            "“Back Up…” and “Restore…” in the window menu keep your settings, macros and dictionary."
        ),
        "target": None,
    },
]


def random_tip():
    """A different tip each time the window opens."""
    return random.choice(TIPS)


class WhatsNewPage:
    """open_setting(key) and show_page(name) take the buttons to what they name."""

    def __init__(self, open_setting, show_page, page_titles):
        self.open_setting = open_setting
        self.show_page = show_page
        self.page_titles = page_titles
        self.page = Adw.PreferencesPage(
            title=_("What's new & tips"), icon_name="dialog-information-symbolic"
        )
        newest = FEATURES[0]["version"]
        news = Adw.PreferencesGroup(title=_("New in {}").format(newest))
        for feature in FEATURES:
            if feature["version"] == newest:
                news.add(self._feature_row(feature))
        self.page.add(news)
        tips = Adw.PreferencesGroup(title=_("Tips"))
        self.tip_rows = []
        for tip in TIPS:
            row = Adw.ActionRow(title=_(tip["text"]), use_markup=False)
            self._add_button(row, tip["target"])
            self.tip_rows.append(row)
            tips.add(row)
        self.page.add(tips)
        self.page.add(self._earlier(newest))

    def _earlier(self, newest):
        """The versions before the newest, folded so the tips stay near the top."""
        self.earlier = Adw.ExpanderRow(title=_("Earlier versions"))
        version = newest
        for feature in FEATURES:
            if feature["version"] == newest:
                continue
            if feature["version"] != version:
                version = feature["version"]
                title = _("New in {}").format(version)
                self.earlier.add_row(Adw.ActionRow(title=title, css_classes=["heading"]))
            self.earlier.add_row(self._feature_row(feature))
        group = Adw.PreferencesGroup()
        group.add(self.earlier)
        return group

    def _feature_row(self, feature):
        row = Adw.ActionRow(title=_(feature["title"]), subtitle=_(feature["how"]), use_markup=False)
        if feature["example"]:
            example = Gtk.Label(
                label=feature["example"],
                css_classes=["typed"],
                valign=Gtk.Align.CENTER,
                wrap=True,
                width_chars=12,
            )
            row.add_suffix(example)
        self._add_button(row, feature["target"])
        if feature.get("link"):
            label, url = feature["link"]
            button = Gtk.Button(label=_(label), valign=Gtk.Align.CENTER)
            button.connect(
                "clicked",
                lambda b: Gtk.UriLauncher(uri=url).launch(b.get_root(), None, None, None),
            )
            button.url = url
            row.add_suffix(button)
        return row

    def _add_button(self, row, target):
        if target is None:
            return
        kind, name = target
        if kind == "setting":
            label = _("Open setting")
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda _b: self.open_setting(name))
        else:
            label = _("Open the {} page").format(self.page_titles[name])
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda _b: self.show_page(name))
        button.target = target
        row.add_suffix(button)
