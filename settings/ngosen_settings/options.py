# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Labels and hints, worded as in the fcitx5 edition so a setting has one name in both."""

from .i18n import N_

POSITIONS = [
    ("Disabled", N_("Disabled")),
    ("Non-Start", N_("Non-Start")),
    ("Everywhere", N_("Everywhere")),
]
# Stored as the fcitx5 edition stores key lists: both keys in either order, with either key.
TOGGLE_KEYS = [
    ("Control+Shift_L Control+Shift_R Shift+Control_L Shift+Control_R", "Ctrl+Shift"),
    ("Shift+Alt_L Shift+Alt_R Alt+Shift_L Alt+Shift_R", "Shift+Alt"),
    ("", N_("Disabled")),
]
# The fcitx5 edition's default, and Shift+~ as ibus-unikey uses. A lone ` is too small to see in a combo.
MODE_MENU_KEYS = [
    ("grave", N_("` (key above Tab)")),
    ("Shift+asciitilde", "Shift+~"),
    ("", N_("Disabled")),
]
# Off by default, as in fcitx5; the menu key stays on ` without Ctrl.
CYCLE_MODE_KEYS = [
    ("", N_("Disabled")),
    ("Control+grave", "Ctrl+`"),
]
# Off by default, as in fcitx5; a key saved there stays offered.
CONVERT_KEYS = [
    ("", N_("Disabled")),
    ("Control+Shift+F6", "Ctrl+Shift+F6"),
]
# Stored by their English labels, in the order of the core's letter case.
CONVERT_CASES = [
    ("Keep", N_("Keep")),
    ("UPPER CASE", N_("UPPER CASE")),
    ("lower case", N_("lower case")),
    ("Sentence case", N_("Sentence case")),
    ("Title Case", N_("Title Case")),
]
# Settings that offer the charsets the engine knows.
CHARSET_KEYS = ("OutputCharset", "ConvertFrom", "ConvertTo")
# An app picks one typing style; the switches are turned on for an app alongside it. The engine
# lists the styles first, as in fcitx5.
TYPING_STYLES = ("Sen", "Preedit", "Off")
MODE_SWITCHES = ("Emoji", "Suggest", "Teencode", "Vim", "Latex")
# The row of each mode on the Modes page, named as on the Per app page.
MODE_TITLES = {
    "Sen": N_("Sen"),
    "Preedit": N_("Preedit"),
    "Off": N_("OFF"),
    "Emoji": N_("Emoji suggestions"),
    "Suggest": N_("Word suggestions"),
    "Teencode": N_("Teencode"),
    "Vim": N_("Vim mode"),
    "Latex": N_("LaTeX symbols"),
}
MODE_MENU_GROUP = N_("Mode menu")
TYPING_STYLES_GROUP = N_("Typing styles")
MODE_SWITCHES_GROUP = N_("Per-app switches")
MODE_SWITCHES_HINT = N_("Each one is turned on for an app on its own; an app can have several.")
# The engine leaves these switches out of the mode menu until one of the settings is on.
HIDDEN_FROM_MENU = {
    "Emoji": (
        ("EmojiSuggestions",),
        N_("Not in the mode menu while Suggest emoji while typing is off."),
    ),
    "Suggest": (
        ("GuessDiacritics", "FixTypos", "LearnDiacritics"),
        N_(
            "Not in the mode menu while adding marks, fixing mistyped words and learning are all off."
        ),
    ),
    "Teencode": (
        ("AutoNonVnRestore",),
        N_("Not in the mode menu while Auto Restore Invalid Words is off."),
    ),
}


def mode_group(name):
    return TYPING_STYLES if name in TYPING_STYLES else MODE_SWITCHES


def mode_order(saved):
    """The mode menu order as the engine shows it: typing styles first, then the switches.

    Each group keeps the saved order; a mode missing from it goes last in its group, and names no
    longer known are left out.
    """
    saved = list(dict.fromkeys((saved or "").split(",")))
    order = []
    for group in (TYPING_STYLES, MODE_SWITCHES):
        order += [n for n in saved if n in group] + [n for n in group if n not in saved]
    return order


def hidden_note(mode, values):
    """(why, setting to open) when the engine leaves a switch out of its menu, else None."""
    if mode not in HIDDEN_FROM_MENU:
        return None
    keys, text = HIDDEN_FROM_MENU[mode]
    if any(values.get(key) == "True" for key in keys):
        return None
    return text, keys[0]


# Named in their own language, as in fcitx5.
UI_LANGUAGES = [("Vietnamese", "Tiếng Việt"), ("English", "English")]
SHOW_MODES = [
    "ShowModeSen",
    "ShowModePreedit",
    "ShowModeEmoji",
    "ShowModeSuggest",
    "ShowModeTeencode",
    "ShowModeOff",
    "ShowModeVim",
    "ShowModeLatex",
]
SHOW_MENUS = [
    "ShowMenuInputMethod",
    "ShowMenuCharset",
    "ShowMenuMacro",
    "ShowMenuCapitalizeMacro",
    "ShowMenuAutoCapitalize",
    "ShowMenuAutoRestore",
    "ShowMenuDictionary",
]
# The keys that pick a mode in the menu, each one letter or digit.
SHORTCUTS = [
    "ShortcutSen",
    "ShortcutPreedit",
    "ShortcutEmoji",
    "ShortcutSuggest",
    "ShortcutTeencode",
    "ShortcutOff",
    "ShortcutVim",
    "ShortcutLatex",
]
MODE_SHOWN = {name: f"ShowMode{name}" for name in MODE_TITLES}
MODE_SHORTCUTS = {name: f"Shortcut{name}" for name in MODE_TITLES}
# Stored by their English labels, as fcitx5 stores the enum.
TOGGLE_SCOPES = [("All apps", N_("All apps")), ("Each app", N_("Each app"))]
EMOJI_OFFER_AT = [
    ("At the end of a sentence", N_("At the end of a sentence")),
    ("After each word", N_("After each word")),
]
# The keys the core gives the offer: ; the first, Tab the second, then digits.
_EMOJI_KEYS = (";", "Tab")
EMOJI_PLACEMENTS = [
    ("After the word", N_("After the word")),
    ("Instead of the word", N_("Instead of the word")),
]
LOCK_KEYS = [("Disabled", N_("Disabled")), ("Shift", "Shift"), ("Ctrl", "Ctrl"), ("Alt", "Alt")]
TIME_FORMATS = [
    ("%H:%M", "15:04 (24h)"),
    ("%H:%M:%S", "15:04:05 (24h)"),
    ("%I:%M %p", "03:04 PM"),
    ("%I:%M:%S %p", "03:04:05 PM"),
    ("", N_("None")),
]
DATE_FORMATS = [
    ("%d/%m/%Y", "dd/MM/yyyy"),
    ("%d/%m/%y", "dd/MM/yy"),
    ("%m/%d/%Y", "MM/dd/yyyy"),
    ("%Y-%m-%d", "yyyy-MM-dd"),
    ("%y-%m-%d", "yy-MM-dd"),
    ("", N_("None")),
]

LABELS = {
    "InputMethod": N_("Input Method"),
    "ToggleKey": N_("Switch Between English and Vietnamese"),
    "ToggleScope": N_("Switch Applies To"),
    "ModeMenuKey": N_("Mode Menu Hotkey"),
    "CycleModeKey": N_("Next Typing Style Hotkey"),
    "ModeOrder": N_("Mode Order"),
    "ShowModeSen": N_("Show Sen"),
    "ShowModePreedit": N_("Show Preedit"),
    "ShowModeOff": N_("Show OFF"),
    "ShowModeVim": N_("Show Vim mode"),
    "ShowModeEmoji": N_("Show emoji suggestions"),
    "ShowModeSuggest": N_("Show word suggestions"),
    "ShowModeTeencode": N_("Show teencode"),
    "ShowModeLatex": N_("Show LaTeX symbols"),
    "UiLanguage": N_("Interface Language"),
    # Under a group title that says where they show, so each is named as in the menu.
    "ShowMenuInputMethod": N_("Input Method"),
    "ShowMenuCharset": N_("Charset"),
    "ShowMenuMacro": N_("Macro"),
    "ShowMenuCapitalizeMacro": N_("Capitalize Macro"),
    "ShowMenuAutoCapitalize": N_("Auto Capitalize"),
    "ShowMenuAutoRestore": N_("Auto Restore Invalid Words"),
    "ShowMenuDictionary": N_("Custom Dictionary"),
    "ShortcutSen": N_("Shortcut for Sen"),
    "ShortcutPreedit": N_("Shortcut for Preedit"),
    "ShortcutOff": N_("Shortcut for OFF"),
    "ShortcutVim": N_("Shortcut for Vim mode"),
    "ShortcutEmoji": N_("Shortcut for emoji suggestions"),
    "ShortcutSuggest": N_("Shortcut for word suggestions"),
    "ShortcutTeencode": N_("Shortcut for teencode"),
    "ShortcutLatex": N_("Shortcut for LaTeX symbols"),
    "EmojiSuggestions": N_("Suggest emoji while typing"),
    "EmojiPlacement": N_("Put a picked emoji"),
    "EmojiOfferAt": N_("Offer emoji"),
    "EnglishEmojiKeywords": N_("English keywords"),
    "EmojiBuiltinWords": N_("Built-in keywords"),
    "ConvertKey": N_("Convert Selected Text Hotkey"),
    "ConvertFrom": N_("Convert From"),
    "ConvertTo": N_("Convert To"),
    "ConvertCase": N_("Letter Case"),
    "ConvertStripDiacritics": N_("Remove Diacritics"),
    "YahooEmoticons": N_("Yahoo Messenger emoticons"),
    "DirectTyping": N_("Mode"),
    "OutputCharset": N_("Output Charset"),
    "EnableCustomKeymap": N_("Custom Keymap"),
    "EnableDictionary": N_("Custom Dictionary"),
    "AutoNonVnRestore": N_("Auto Restore Invalid Words"),
    "LockWordModifier": N_("Key to Keep the Word as Typed"),
    "ModernStyle": N_("Use oà, uý (Instead Of òa, úy)"),
    "FreeMarking": N_("Allow Type With More Freedom"),
    "BackspaceRemovesTone": N_("Backspace Removes the Tone Mark"),
    "RetoneSelection": N_("Change the tone of a typed word"),
    "RawWordAfterSlash": N_("Type a word that starts with / as is"),
    "RetypeAfterSwitch": N_("Retype text typed before switching on"),
    "W2U": N_("Type w to Produce ư"),
    "BracketTransform": N_("Type [ -> ơ, ] -> ư, { -> Ơ, } -> Ư"),
    "AutoCapitalizeAfterPunctuation": N_("Capitalize the start of a sentence or line"),
    "DoubleSpaceToPeriod": N_("Double Space to Period"),
    "DoubleHyphenToEmDash": N_("Double Hyphen to Em-Dash (--)"),
    "EnableMacro": N_("Enable Macro"),
    "CapitalizeMacro": N_("Capitalize Macro"),
    "EnableMacroInOffMode": N_("Macros while typing English"),
    "TimeFormat": N_("Time Format ($TIME in macro)"),
    "DateFormat": N_("Date Format ($DATE in macro)"),
    "ChatShorthand": N_("Expand chat abbreviations"),
    "ChatShorthandInTerminals": N_("Also in terminals, with slip fixes"),
    "GuessDiacritics": N_("Add marks to words typed without them"),
    "FixTypos": N_("Fix mistyped words"),
    "GuessInTerminals": N_("Guess in terminals too"),
    "GuessSayings": N_("Know sayings and old verse"),
    "LearnDiacritics": N_("Learn from what you type"),
    "PhraseSuggestions": N_("Phrase suggestions"),
}

HINTS = {
    "ConvertKey": N_(
        "Select text in an app, then press this key. The text changes in place; Ctrl+Z brings it back."
    ),
    "ConvertFrom": N_("Old documents are often TCVN3."),
    "ConvertStripDiacritics": N_("Tiếng Việt becomes Tieng Viet."),
    "ToggleKey": N_(
        "Tap the keys together and let go; the top bar shows V or E. Super+Space still switches input sources."
    ),
    "ToggleScope": N_(
        "All apps switches English/Vietnamese everywhere except apps set to OFF; Each app remembers a separate choice for each app."
    ),
    "ModeMenuKey": N_(
        "Opens a menu to pick Sen, underlined typing or Off for the app in use. Press it twice to type the key itself; while typing English it types as usual."
    ),
    "UiLanguage": N_("The top bar menu changes at once, this window the next time it opens."),
    "CycleModeKey": N_(
        "Moves the app in use to the next of the typing styles below, and remembers it for that app."
    ),
    "ModeOrder": N_(
        "With the mode menu open, press a mode's key to pick it for the app in use. Pick the app's usual mode again to make it follow the global setting."
    ),
    "OutputCharset": N_(
        "Keep Unicode unless an old document or app needs another one, such as TCVN3 (ABC). "
        "Unicode tổ hợp sends tone marks apart from their letters, which terminals and many apps "
        "handle badly. Cứu dấu works only with Unicode."
    ),
    "EnableCustomKeymap": N_("The keys below, used when the input method is Custom."),
    "EnableDictionary": N_(
        "Check spelling against the list below. Off: the list that comes with Ngó Sen."
    ),
    "AutoNonVnRestore": N_("Typing windows still gives windows."),
    "LockWordModifier": N_(
        "Tap the key alone to keep the word as shown: tunx, Ctrl → tũn, with no restore or macro. Alt also shows the menu bar in some apps."
    ),
    "ModernStyle": N_("hoà, khoẻ, thuý, tuỳ. Off: hòa, khỏe, thúy, tùy."),
    "FreeMarking": N_("Tone marks can also go at the end of the word."),
    "BackspaceRemovesTone": N_(
        "z in Telex (0 in VNI) removes the tone mark even with this off. On a word without one, Backspace deletes as usual."
    ),
    "RawWordAfterSlash": N_(
        "/cost and /usr/share stay as typed, at the start of a line or after a space, so chat commands and file paths work. và/hoặc and @tên still get tones."
    ),
    "RetoneSelection": N_(
        "Click right after chao, or select it in an X11 app, and type f to get chào; Tab or Esc puts the key back. "
        "In the underline mode, select chao in a GTK 4 app or Chrome and type f; f again puts the key back."
    ),
    "RetypeAfterSwitch": N_(
        "Typed vieetj in English? Switch to Vietnamese and it becomes việt; Tab or Esc puts it back. Where a word may be English on purpose, Enter retypes and Tab or Esc keeps it."
    ),
    "W2U": N_(
        "Non-Start: nhw → như, but w alone stays w. Everywhere: w alone gives ư too. uw always gives ư."
    ),
    "BracketTransform": N_("ch]a → chưa, m[f → mờ. Type a bracket twice to get it back: [[ → [."),
    "AutoCapitalizeAfterPunctuation": N_("ban. tooi → ban. Tôi. The same after Enter."),
    "DoubleSpaceToPeriod": N_("ban and Space twice gives “ban. ”."),
    "DoubleHyphenToEmDash": N_("a--b → a—b."),
    "EnableMacroInOffMode": N_(
        "With Enable Macro on, a macro such as ko → không expands even in English."
    ),
    "TimeFormat": N_("Macros support dynamic placeholders: $TIME and $DATE."),
    "ChatShorthand": N_(
        "ko gives không, dc gives được. Backspace right after the space gives back what you typed."
    ),
    "ChatShorthandInTerminals": N_(
        "For chatting in a terminal app, in Gõ Sen. Commands get them too: cd ko becomes cd không. "
        "Two keys swapped or one too many are fixed when sure: xin hcaof becomes xin chào."
    ),
    # Unlike fcitx5, IBus reports the text around the cursor too late for the core to undo a
    # guess or a fix, so Backspace and Ctrl do not put such a word back here.
    "GuessDiacritics": N_(
        "Adds marks to words typed without them: toi di hoc becomes toi đi học, tôi khong biet"
        " becomes tôi không biết. It also changes words meant without marks, such as mac, so it is"
        " off by default. Once a sentence has a word you typed with marks, a plain word that is a"
        " word as it is stays so: tôi thay pin keeps thay. The first word of a sentence keeps the"
        " marks you typed. Made for everyday typing; do not expect much from whole sentences typed"
        " without marks. Never in password fields. With IBus a guessed word cannot be put back"
        " with Backspace or Ctrl: delete it and type it again."
    ),
    "FixTypos": N_(
        "Fixes a word whose keys slipped, keeping the marks you typed: xem phmi becomes xem phim,"
        " mọi mguoifw becomes mọi người. With Đoán dấu off, a word you typed without marks, such as"
        " mac, is given none. With IBus a fixed word cannot be put back with Backspace: delete it"
        " and type it again."
    ),
    "GuessInTerminals": N_(
        "Adds marks and fixes typos in terminals too. A terminal does not let Ngó Sen read back"
        " what you typed, so changes there are wrong more often."
    ),
    "GuessSayings": N_(
        "Ca dao, tục ngữ and verse typed without marks get the marks of a list of about 43,000"
        " lines once four words in a row match. Uses about 8 MB more memory, which stays taken"
        " until Ngó Sen restarts even after you turn this off."
    ),
    "LearnDiacritics": N_(
        "Words you type with marks are kept on this computer so guesses fit how you write, even"
        " while adding marks and fixing typos are off. Never in password fields, and never sent"
        " anywhere."
    ),
    "PhraseSuggestions": N_(
        "Also offers the word being typed with the word that often follows it, such as công ty for"
        " cong."
    ),
    "EmojiSuggestions": N_(
        "cười shows ; 😂 Tab 🤣 … next to the cursor; press a key to put that emoji in, and Backspace"
        " right after to take it back. Esc keeps the word. haha and :) are replaced. Only where the"
        " hint is known to show."
    ),
    "EmojiBuiltinWords": N_(
        "Off: only the words you turn on below offer emoji. Click a word to turn it on, or Turn all"
        " on for every word of that emoji."
    ),
    "YahooEmoticons": N_(
        "=)) and :x offer 🤣 and 😍, like on Yahoo Messenger; picking one swaps the code for the emoji."
    ),
    "EmojiPlacement": N_(
        "After the word: cười 😂. Instead of the word: 😂. haha and :) are always replaced."
    ),
    "EnglishEmojiKeywords": N_(
        "cat and thumbs up also offer 🐈 and 👍, from the Unicode list of English words. Words that"
        " are also Vietnamese, like can, are left out."
    ),
    "EmojiOfferAt": N_(
        "At the end of a sentence: the emoji of the sentence show while you type. After . ! ? or a"
        " short pause, press the key of the one you want; it goes at the cursor. Esc hides them until"
        " the next sentence."
        " After each word: the list shows as soon as a keyword is typed."
    ),
}

# What a word looks like while typing it, shown under the input method.
TYPING_EXAMPLES = {
    "Telex": "vieetj → việt",
    "VNI": "vie65t → việt",
    "VIQR": "vie^.t → việt",
    "Telex + VNI": "vieetj → việt",
    "Telex + VNI + VIQR": "vieetj → việt",
}

# Pages and their groups, in the order they show.
TYPING_GROUPS = [
    (
        None,
        [
            "InputMethod",
            "ToggleKey",
            "ToggleScope",
            "DirectTyping",
            "OutputCharset",
        ],
    ),
    (
        N_("Tone marks"),
        [
            "AutoNonVnRestore",
            "LockWordModifier",
            "ModernStyle",
            "FreeMarking",
            "BackspaceRemovesTone",
            "RetoneSelection",
            "W2U",
            "BracketTransform",
        ],
    ),
    (
        N_("Quick typing"),
        [
            "RetypeAfterSwitch",
            "AutoCapitalizeAfterPunctuation",
            "DoubleSpaceToPeriod",
            "DoubleHyphenToEmDash",
            "RawWordAfterSlash",
        ],
    ),
    (N_("Show in the top bar menu"), SHOW_MENUS),
    (N_("Language"), ["UiLanguage"]),
]
# The Convert page, as in fcitx5.
CONVERT_CHARSETS = N_("Charsets")
CONVERT_GROUPS = [
    (N_("Hotkey"), ["ConvertKey"]),
    (CONVERT_CHARSETS, ["ConvertFrom", "ConvertTo"]),
    (N_("After converting"), ["ConvertStripDiacritics", "ConvertCase"]),
]
# The Emoji page, as in fcitx5.
EMOJI_SETTINGS = [
    "EmojiSuggestions",
    "EmojiOfferAt",
    "EmojiPlacement",
    "EmojiBuiltinWords",
    "YahooEmoticons",
    "EnglishEmojiKeywords",
]
MACRO_SWITCHES = ["EnableMacro", "CapitalizeMacro", "EnableMacroInOffMode"]
CHAT_SHORTHAND_SWITCHES = ["ChatShorthand", "ChatShorthandInTerminals"]
# The Word guessing page, as in fcitx5.
LEARNING_GROUP = N_("Learning")
SUGGESTIONS_GROUP = N_("Word suggestions")
GUESSING_GROUPS = [
    (N_("Adding marks"), ["GuessDiacritics", "GuessSayings"]),
    (N_("Fixing typos"), ["FixTypos", "GuessInTerminals"]),
    (LEARNING_GROUP, ["LearnDiacritics"]),
    (SUGGESTIONS_GROUP, ["PhraseSuggestions"]),
]
# Settings that do nothing unless another one holds True; their rows go grey, as in fcitx5.
# A tuple names settings of which any one will do: fixing typos and learning read Đoán dấu's table.
DEPENDS = {
    "GuessInTerminals": ("GuessDiacritics", "FixTypos"),
    "GuessSayings": "GuessDiacritics",
    "PhraseSuggestions": ("GuessDiacritics", "FixTypos", "LearnDiacritics"),
    "ChatShorthandInTerminals": "ChatShorthand",
    "YahooEmoticons": "EmojiBuiltinWords",
    "EnglishEmojiKeywords": "EmojiBuiltinWords",
}
# The mode of apps not set on their own, shown as the fcitx5 edition shows its Mode: (saved value, label, hint).
TYPING_MODES = [
    ("True", N_("Sen"), N_("Text goes straight into the app as you type.")),
    (
        "False",
        N_("Preedit"),
        N_(
            "The word is underlined until it is done. Use it in an app that Sen does not work with."
        ),
    ),
]

CHOICES = {
    "ToggleKey": TOGGLE_KEYS,
    "ToggleScope": TOGGLE_SCOPES,
    "ModeMenuKey": MODE_MENU_KEYS,
    "CycleModeKey": CYCLE_MODE_KEYS,
    "UiLanguage": UI_LANGUAGES,
    "W2U": POSITIONS,
    "BracketTransform": POSITIONS,
    "LockWordModifier": LOCK_KEYS,
    "TimeFormat": TIME_FORMATS,
    "DateFormat": DATE_FORMATS,
    "EmojiPlacement": EMOJI_PLACEMENTS,
    "EmojiOfferAt": EMOJI_OFFER_AT,
    "ConvertKey": CONVERT_KEYS,
    "ConvertCase": CONVERT_CASES,
}


def is_switch(key):
    return key not in CHOICES and key not in SHORTCUTS and key not in ("InputMethod", *CHARSET_KEYS)


def controllers(key):
    """The settings key needs one of to do anything; none when it needs no other."""
    needed = DEPENDS.get(key, ())
    return (needed,) if isinstance(needed, str) else needed


def emoji_pick_example(emoji):
    """The offer as it shows, such as "; 😂  Tab 🤣  1. 😄"."""
    labels = [*_EMOJI_KEYS, *(f"{i}." for i in range(1, len(emoji) - len(_EMOJI_KEYS) + 1))]
    return "  ".join(f"{k} {e}" for k, e in zip(labels, emoji))


def shortcut_problem(key, value, values):
    """Why value cannot pick the mode of key, given the saved values of the other shortcuts."""
    if len(value) != 1 or not value.isascii() or not value.isalnum():
        return N_("One letter or digit.")
    if any(values.get(other, "").lower() == value.lower() for other in SHORTCUTS if other != key):
        return N_("Another mode already uses this key.")
    return None


# A key with symbols, as `>=` for ≥ or `g.h` for GitHub, is replaced once typed at a word start, as
# the engine ends a word at each symbol; its letters are the plain keys typed. In macro files a colon
# parts key from text, and a line beginning with # or ; is a comment.
KEY_SYMBOLS = frozenset(",;.\"'!?<>=+-*/\\_~`@#$%^&(){}[]|")


def valid_macro_key(key):
    """Letters and digits, or keyboard symbols with plain letters, as the fcitx5 edition allows."""
    if not key or key.startswith(("#", ";")):
        return False
    if key.isalnum():
        return True
    typed = all(c in KEY_SYMBOLS or (c.isascii() and c.isalnum()) for c in key)
    return typed and any(c in KEY_SYMBOLS for c in key)
