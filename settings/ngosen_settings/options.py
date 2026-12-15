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
# fcitx5 drags the modes into any order; these are the common ones, and a saved order stays offered.
MODE_ORDERS = [
    ("Sen,Preedit,Emoji,Suggest,Teencode,Off,Vim", N_("Sen, Preedit, OFF")),
    ("Preedit,Sen,Emoji,Suggest,Teencode,Off,Vim", N_("Preedit, Sen, OFF")),
    ("Off,Sen,Preedit,Emoji,Suggest,Teencode,Vim", N_("OFF, Sen, Preedit")),
]
# The labels above name only these, the order of the switches around them aside.
ORDERED_MODES = ("Sen", "Preedit", "Off")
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
]
# Stored by their English labels, as fcitx5 stores the enum.
TOGGLE_SCOPES = [("All apps", N_("All apps")), ("Each app", N_("Each app"))]
EMOJI_OFFER_AT = [
    ("At the end of a sentence", N_("At the end of a sentence")),
    ("After each word", N_("After each word")),
]
# Stored by their English labels, in the order of the core's EmojiPickKeys.
EMOJI_PICK_KEYS = [
    ("; the first, Tab the second", N_("; the first, Tab the second")),
    ("Tab the first, ; the second", N_("Tab the first, ; the second")),
    ("; the first", N_("; the first")),
    ("Tab the first", N_("Tab the first")),
    ("Tab numbers them, then a digit", N_("Tab numbers them, then a digit")),
]
# The EmojiPickKeys value where Tab numbers the list and a digit picks.
EMOJI_TAB_NUMBERS = "Tab numbers them, then a digit"
_EMOJI_KEYS = {
    "; the first, Tab the second": (";", "Tab"),
    "Tab the first, ; the second": ("Tab", ";"),
    "; the first": (";",),
    "Tab the first": ("Tab",),
}
EMOJI_SHOWN = [(str(n), str(n)) for n in range(1, 6)]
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
# Stored by their English labels, as fcitx5 stores the enums.
FIX_STRENGTHS = [("Cautious", N_("Cautious")), ("Medium", N_("Medium")), ("Strong", N_("Strong"))]
KEEP_AFTER = [
    ("Once", N_("Once")),
    ("Two times", N_("Two times")),
    ("Three times", N_("Three times")),
]
WORD_PHRASES = [
    ("Off", N_("Off")),
    ("2 words", N_("2 words")),
    ("3 words (experimental)", N_("3 words (experimental)")),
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
    "CycleModeKey": N_("Cycle Mode Hotkey"),
    "ModeOrder": N_("Mode Order"),
    "ShowModeSen": N_("Show Sen"),
    "ShowModePreedit": N_("Show Preedit"),
    "ShowModeOff": N_("Show OFF"),
    "ShowModeVim": N_("Show Vim mode"),
    "ShowModeEmoji": N_("Show emoji suggestions"),
    "ShowModeSuggest": N_("Show word suggestions"),
    "ShowModeTeencode": N_("Show teencode"),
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
    "EmojiSuggestions": N_("Suggest emoji while typing"),
    "EmojiPlacement": N_("Put a picked emoji"),
    "EmojiOfferAt": N_("Offer emoji"),
    "EnglishEmojiKeywords": N_("English keywords"),
    "EmojiBuiltinWords": N_("Built-in keywords"),
    "EmojiPickKeys": N_("Keys to pick an emoji"),
    "EmojiShown": N_("Most emoji shown"),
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
    "DdFreeStyle": N_("Allow dd To Produce đ When Auto Restore Invalid Words Is On"),
    "ModernStyle": N_("Use oà, uý (Instead Of òa, úy)"),
    "FreeMarking": N_("Allow Type With More Freedom"),
    "BackspaceRemovesTone": N_("Backspace Removes the Tone Mark"),
    "RetoneSelection": N_("Change the tone of a typed word"),
    "RawWordAfterSlash": N_("Type a word that starts with / as is"),
    "RetypeAfterSwitch": N_("Retype text typed before switching on"),
    "W2U": N_("Type w to Produce ư"),
    "BracketTransform": N_("Type [ -> ơ, ] -> ư, { -> Ơ, } -> Ư"),
    "AutoCapitalizeAfterPunctuation": N_(
        "Auto capitalize after sentence-ending punctuation (. ! ? Enter)"
    ),
    "CapitalizeStartOfText": N_("Capitalize the first letter of the text or of a line"),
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
    "GuessFixStrength": N_("How boldly to fix"),
    "WideFixing": N_("Fix words two or three keys off too (experiment)"),
    "GuessInTerminals": N_("Guess in terminals too"),
    "GuessSayings": N_("Know sayings and old verse"),
    "LearnDiacritics": N_("Learn from what you type"),
    "KeepAfter": N_("Keep a word as typed once put back"),
    "WordPhrases": N_("Phrase suggestions"),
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
        "Moves the app in use to the next mode in the list below, and remembers it for that app."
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
    "DdFreeStyle": N_("dd and Space stays đ instead of going back to dd."),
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
    "CapitalizeStartOfText": N_(
        "xin → Xin in an empty field or on a new line. Not in address bars or some apps; on GNOME 47 and later, Chrome and similar apps skip an empty field."
    ),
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
    "GuessFixStrength": N_(
        "Stronger fixes more typos, and now and then changes a word that was right. A new level"
        " applies from the next thing you type."
    ),
    "WideFixing": N_(
        "An experiment, with Telex only. Also fixes a word with two or three keys slipped to a key"
        " next to them, as phone keyboards do: rhyws becomes thứ, ffuwowhgf becomes trường. It may"
        " change a short word it does not know, such as env to ven: delete it and type it again."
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
    "WordPhrases": N_(
        "Also offers the word being typed with the words that often follow it, such as công ty"
        " for cong. With 3 words, a third word comes only when it is likely."
    ),
    "EmojiSuggestions": N_(
        "cười shows ; 😂 Tab 🤣 … next to the cursor; press a key to put that emoji in, and Backspace"
        " right after to take it back. Esc keeps the word. haha and :) are replaced. Only where the"
        " hint is known to show."
    ),
    "EmojiPickKeys": N_(
        "Each emoji shows its key; the ones after those take 1, 2, 3. With one emoji, ; and Tab"
        " both pick it. Tab numbers them: Tab, then a digit, as with VNI, whose digits add marks."
    ),
    "EmojiShown": N_("A keyword has at most 5 emoji."),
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
            "ModeMenuKey",
            "CycleModeKey",
            "DirectTyping",
            "OutputCharset",
        ],
    ),
    (
        N_("Tone marks"),
        [
            "AutoNonVnRestore",
            "LockWordModifier",
            "DdFreeStyle",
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
            "CapitalizeStartOfText",
            "DoubleSpaceToPeriod",
            "DoubleHyphenToEmDash",
            "RawWordAfterSlash",
        ],
    ),
    (N_("Mode menu"), ["ModeOrder", *SHOW_MODES, *SHORTCUTS]),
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
    "EmojiPickKeys",
    "EmojiShown",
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
    (N_("Fixing typos"), ["FixTypos", "GuessFixStrength", "WideFixing", "GuessInTerminals"]),
    (LEARNING_GROUP, ["LearnDiacritics"]),
    (SUGGESTIONS_GROUP, ["WordPhrases"]),
]
# Kept in the file the fcitx5 edition shares, but not shown: the core counts a word as put back
# only through Backspace or Ctrl right after a guess, which IBus reports too late for.
NOT_SHOWN = ("KeepAfter",)
# Settings that do nothing unless another one holds True; their rows go grey, as in fcitx5.
# A tuple names settings of which any one will do: fixing typos and learning read Đoán dấu's table.
DEPENDS = {
    "GuessFixStrength": "FixTypos",
    "WideFixing": "FixTypos",
    "GuessInTerminals": ("GuessDiacritics", "FixTypos"),
    "GuessSayings": "GuessDiacritics",
    "WordPhrases": ("GuessDiacritics", "FixTypos", "LearnDiacritics"),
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
    "ModeOrder": MODE_ORDERS,
    "UiLanguage": UI_LANGUAGES,
    "W2U": POSITIONS,
    "BracketTransform": POSITIONS,
    "LockWordModifier": LOCK_KEYS,
    "TimeFormat": TIME_FORMATS,
    "DateFormat": DATE_FORMATS,
    "EmojiPlacement": EMOJI_PLACEMENTS,
    "EmojiOfferAt": EMOJI_OFFER_AT,
    "EmojiPickKeys": EMOJI_PICK_KEYS,
    "EmojiShown": EMOJI_SHOWN,
    "ConvertKey": CONVERT_KEYS,
    "ConvertCase": CONVERT_CASES,
    "GuessFixStrength": FIX_STRENGTHS,
    "KeepAfter": KEEP_AFTER,
    "WordPhrases": WORD_PHRASES,
}


def is_switch(key):
    return key not in CHOICES and key not in SHORTCUTS and key not in ("InputMethod", *CHARSET_KEYS)


def controllers(key):
    """The settings key needs one of to do anything; none when it needs no other."""
    needed = DEPENDS.get(key, ())
    return (needed,) if isinstance(needed, str) else needed


def emoji_pick_example(value, emoji):
    """The offer as it shows with the keys chosen, such as "; 😂  Tab 🤣  1. 😄"."""
    keys = _EMOJI_KEYS.get(value, _EMOJI_KEYS["; the first, Tab the second"])
    labels = [*keys, *(f"{i}." for i in range(1, len(emoji) - len(keys) + 1))]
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
