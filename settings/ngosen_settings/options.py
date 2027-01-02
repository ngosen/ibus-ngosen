# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Labels and hints, worded as in the fcitx5 edition so a setting has one name in both."""

from .i18n import N_, _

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
# What the mode menu lists after the typing modes; an app that has one on still lists it.
MODE_SWITCHES = ("ShowModeTeencode", "ShowModeVim", "ShowModeLatex")
# The engine leaves teencode out of the mode menu while this is off.
TEENCODE_NEEDS = "AutoNonVnRestore"
TEENCODE_LEFT_OUT = N_("Not in the menu while {} is off.")


# Named in their own language, as in fcitx5.
UI_LANGUAGES = [("Vietnamese", "Tiếng Việt"), ("English", "English")]
# Stored by their English labels, as fcitx5 stores the enum.
TOGGLE_SCOPES = [("All apps", N_("All apps")), ("Each app", N_("Each app"))]
LOCK_KEYS = [("Disabled", N_("Disabled")), ("Shift", "Shift"), ("Ctrl", "Ctrl"), ("Alt", "Alt")]
# Choices shown as one check box: the value it sets when ticked, and when not, as in fcitx5.
ON_OFF = {"LockWordModifier": ("Ctrl", "Disabled")}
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
    "ShowModeVim": N_("Show Vim mode"),
    "ShowModeTeencode": N_("Show teencode"),
    "ShowModeLatex": N_("Show LaTeX symbols"),
    "UiLanguage": N_("Interface Language"),
    "ConvertKey": N_("Convert Selected Text Hotkey"),
    "ConvertFrom": N_("Convert From"),
    "ConvertTo": N_("Convert To"),
    "ConvertCase": N_("Letter Case"),
    "ConvertStripDiacritics": N_("Remove Diacritics"),
    "DirectTyping": N_("Mode"),
    "OutputCharset": N_("Output Charset"),
    "EnableCustomKeymap": N_("Custom Keymap"),
    "EnableDictionary": N_("Custom Dictionary"),
    "AutoNonVnRestore": N_("Auto Restore Invalid Words"),
    "PreferEnglish": N_("Prefer English words with the same keys"),
    "DropExtraKeys": N_("Drop extra keys and add missing spaces"),
    "LockWordModifier": N_("Key to Keep the Word as Typed"),
    "RetoneSelection": N_("Change the tone of a typed word"),
    "RetypeAfterSwitch": N_("Retype text typed before switching on"),
    "W2U": N_("Type w to Produce ư"),
    "BracketTransform": N_("Type [ -> ơ, ] -> ư, { -> Ơ, } -> Ư"),
    "AutoCapitalizeAfterPunctuation": N_("Capitalize the start of a sentence"),
    "CapitalizeStartOfText": N_("Capitalize the start of a line"),
    "DoubleSpaceToPeriod": N_("Double Space to Period"),
    "DoubleHyphenToEmDash": N_("Double Hyphen to Em-Dash (--)"),
    "ShortFinals": N_("One key for ng, nh and ch at the end of a word"),
    "ShortOnsets": N_("One key for đ, ph, gi and qu at the start of a word"),
    "EnableMacro": N_("Enable Macro"),
    "TimeFormat": N_("Time Format ($TIME in macro)"),
    "DateFormat": N_("Date Format ($DATE in macro)"),
    "ChatShorthand": N_("Expand chat abbreviations"),
    "ChatShorthandInTerminals": N_("Also in terminals, with slip fixes"),
    "GuessDiacritics": N_("Add marks to words typed without them"),
    "FixMisspellings": N_("Fix mixed-up hỏi and ngã"),
    "FixTypos": N_("Fix mistyped words"),
    "LearnDiacritics": N_("Learn from what you type"),
}

HINTS = {
    "ConvertKey": N_(
        "Select text in an app, then press this key. The text changes in place; Ctrl+Z brings it back."
    ),
    "ConvertFrom": N_("Old documents are often TCVN3."),
    "ToggleKey": N_(
        "Tap the keys together and let go; the top bar shows V or E. Super+Space still switches input sources."
    ),
    "ToggleScope": N_(
        "All apps switches English/Vietnamese everywhere except apps set to OFF; Each app remembers a separate choice for each app."
    ),
    "ModeMenuKey": N_("Opens a menu to pick Sen, underlined typing or Off for the app in use."),
    "UiLanguage": N_("The top bar menu changes at once, this window the next time it opens."),
    "ShowModeTeencode": N_("Key t in the menu. Keeps words like zậy, đag and nhữg."),
    "ShowModeVim": N_("Key v in the menu. Commands after Esc go through as typed."),
    "ShowModeLatex": N_("Key l in the menu. \\alpha gives α."),
    "OutputCharset": N_(
        "Keep Unicode unless an old document or app needs another one, such as TCVN3 (ABC)."
    ),
    "EnableCustomKeymap": N_("The keys below, used when the input method is Custom."),
    "EnableDictionary": N_(
        "Check spelling against the list below. Off: the list that comes with Ngó Sen."
    ),
    "AutoNonVnRestore": N_("Typing google still gives google, not gôgle."),
    "PreferEnglish": N_("is and of stay English. Off gives í and ò first."),
    "DropExtraKeys": N_(
        "Applies to every word when you press Space. When off, only Fix mistyped words may still"
        " drop a key, if it is on."
    ),
    "LockWordModifier": N_(
        "Tap the key alone to keep the word as shown, with no restore or macro."
    ),
    "RetoneSelection": N_(
        "Click right after chao, or select it in an X11 app, and type f to get chào; Tab or Esc puts the key back."
    ),
    "RetypeAfterSwitch": N_(
        "Typed vieetj in English? Switch to Vietnamese and it becomes việt; Tab or Esc puts it back."
    ),
    "W2U": N_("Non-Start: w alone stays w. Everywhere: w alone gives ư too. uw always gives ư."),
    "BracketTransform": N_("Type a bracket twice to get it back: [[ → [."),
    "AutoCapitalizeAfterPunctuation": N_("The first word after . ! or ?"),
    "CapitalizeStartOfText": N_(
        "The first word in an empty field too. Leave it off if sign-in names get a capital."
    ),
    "DoubleSpaceToPeriod": N_("ban and Space twice gives “ban. ”."),
    "ShortFinals": N_(
        "At the end of a word, g for ng, h for nh and k for ch. A few English words change too:"
        " log gives long."
    ),
    "ShortOnsets": N_(
        "At the start of a word, z for đ, f for ph, j for gi and q for qu. zalo and facebook stay"
        " as typed, but fair gives phải."
    ),
    "TimeFormat": N_("Macros support dynamic placeholders: $TIME and $DATE."),
    "ChatShorthand": N_("Backspace right after the space gives back what you typed."),
    "ChatShorthandInTerminals": N_("For chatting in a terminal app, in Gõ Sen."),
    "GuessDiacritics": N_(
        "Adds marks to words typed without them. It also changes words meant without marks, such"
        " as mac, so it is off by default."
    ),
    "FixMisspellings": N_(
        "Backspace right after the space gives back what you typed. Words you added to the dictionary stay."
    ),
    "FixTypos": N_(
        "Fixes a word whose keys slipped, keeping the marks you typed. Backspace right after a fixed"
        " word puts it back as typed."
    ),
    "LearnDiacritics": N_(
        "Words you type with marks are kept on this computer so guesses fit how you write. Never"
        " sent anywhere."
    ),
}

# The rest of a hint, shown in place on asking, so the line under a setting stays short, as in
# fcitx5. Unlike in fcitx5, Ctrl puts no guess or fix back here; Backspace does.
MORE = {
    "GuessDiacritics": N_(
        "tôi khong biet becomes tôi không biết. Once a sentence has a word you typed with marks, a"
        " plain word that is a word as it is stays so: tôi thay pin keeps thay. The first word of a"
        " sentence keeps the marks you typed. Made for everyday typing; do not expect much from"
        " whole sentences typed without marks. A word can change again as the next ones come;"
        " Backspace right after a word puts it back as typed. Never in password fields."
    ),
    "FixTypos": N_(
        "mọi mguoifw becomes mọi người. With Đoán dấu off, a word you typed without marks, such as"
        " mac, is given none."
    ),
    "LearnDiacritics": N_(
        "This goes on while adding marks and fixing typos are off. A word you put back twice, with"
        " Backspace, is then typed as it was. Never in password fields."
    ),
    "ChatShorthand": N_("To keep one as typed, turn off Expand for it in the macro list."),
    "ChatShorthandInTerminals": N_(
        "Commands get them too. Two keys swapped or one too many are fixed when sure."
    ),
    "RetoneSelection": N_(
        "In the underline mode, select chao in a GTK 4 app or Chrome and type f; f again puts the key back."
    ),
    "RetypeAfterSwitch": N_(
        "Where a word may be English on purpose, Enter retypes and Tab or Esc keeps it."
    ),
    "ModeMenuKey": N_(
        "Press it twice to type the key itself; while typing English it types as usual. OFF keeps"
        " the app in English even when other apps type Vietnamese."
    ),
    "OutputCharset": N_(
        "Unicode tổ hợp sends tone marks apart from their letters, which terminals and many apps"
        " handle badly. Cứu dấu works only with Unicode."
    ),
}

# In place of HINTS while the input method is VNI, as in fcitx5.
VNI_HINTS = {
    # google comes out right in VNI with or without the setting.
    "AutoNonVnRestore": N_("Typing iphone17 still gives iphone17, not iphoné7."),
    "PreferEnglish": N_("Only for Telex: VNI types marks with digits, so is stays is."),
    "ShortFinals": N_(
        "At the end of a word, g for ng, h for nh and k for ch. A few English words and codes"
        " change too: log gives long, log2 gives lòng."
    ),
    "ShortOnsets": N_(
        "At the start of a word, z for đ, f for ph, j for gi and q for qu. zalo and facebook stay"
        " as typed, but fan1 gives phán."
    ),
}

# The keys typed and what they give, on a line of its own under the hint, as in fcitx5.
EXAMPLES = {
    "FixMisspellings": "chổ → chỗ    cũa → của",
    "FixTypos": "xem phmi → xem phim",
    "ChatShorthand": "ko → không    dc → được",
    "ChatShorthandInTerminals": "cd ko → cd không    xin hcaof → xin chào",
    "W2U": "nhw → như",
    "BracketTransform": "ch]a → chưa    m[f → mờ",
    "ShortFinals": "khoog → không    ah → anh",
    "ShortOnsets": "zi → đi    jos → gió",
    "AutoCapitalizeAfterPunctuation": "ban. tooi → ban. Tôi",
    "CapitalizeStartOfText": "xin → Xin",
    "GuessDiacritics": "toi di hoc → toi đi học",
    "PreferEnglish": "is → is    em is → em í",
    "DropExtraKeys": "đượcd → được    côngty → công ty",
    "LockWordModifier": "tunx, Ctrl → tũn",
    "DoubleHyphenToEmDash": "a--b → a—b",
    "ConvertStripDiacritics": "Tiếng Việt → Tieng Viet",
}

# In place of EXAMPLES while the input method is VNI.
VNI_EXAMPLES = {
    "BracketTransform": "ch]a → chưa    m[2 → mờ",
    "ShortFinals": "kho6g → không    ah → anh",
    "ShortOnsets": "zi → đi    fai3 → phải",
    # A slip with a tone digit in it is left alone, so the word fixed here has none.
    "ChatShorthandInTerminals": "cd ko → cd không    hoc5 snih → học sinh",
    "AutoCapitalizeAfterPunctuation": "ban. to6i → ban. Tôi",
    "PreferEnglish": "is → is    now → now",
    "LockWordModifier": "tun4, Ctrl → tũn",
}


def example(key, vni=False):
    return VNI_EXAMPLES[key] if vni and key in VNI_EXAMPLES else EXAMPLES.get(key, "")


def with_example(hint, shown):
    """A hint and its example as the one text a row has room for."""
    return "\n".join(text for text in (hint, shown) if text)


# What a word looks like while typing it, shown under the input method.
TYPING_EXAMPLES = {
    "Telex": "vieetj → việt",
    "VNI": "vie65t → việt",
    "VIQR": "vie^.t → việt",
    "Telex + VNI": "vieetj → việt",
    "Telex + VNI + VIQR": "vieetj → việt",
}

# Pages and their groups, in the order they show. The Typing page, as in fcitx5.
LEARNING_GROUP = N_("Learning")
TYPING_GROUPS = [
    (None, ["InputMethod", "ToggleKey"]),
    (N_("Fixing typos"), ["FixMisspellings", "FixTypos"]),
    (LEARNING_GROUP, ["LearnDiacritics"]),
]
# The Quick typing page, as in fcitx5: the macros first, then these groups.
MACROS_GROUP = N_("Macros")
TYPING_KEYS_GROUP = N_("Typing keys")
SHORT_TYPING_GROUP = N_("Short typing")
QUICK_GROUPS = [
    (TYPING_KEYS_GROUP, ["W2U", "BracketTransform"]),
    (SHORT_TYPING_GROUP, ["ShortFinals", "ShortOnsets"]),
    (
        N_("Punctuation and capitals"),
        ["DoubleSpaceToPeriod", "AutoCapitalizeAfterPunctuation", "CapitalizeStartOfText"],
    ),
]
# The Advanced page, as in fcitx5: groups start folded, except Other.
FIXING_GROUP = N_("Fixing words")
MODE_GROUP = N_("Mode and charset")
LISTS_GROUP = N_("Dictionary and keymap")
# Settings that would each be a group of one, below the folded groups.
OTHER_GROUP = N_("Other")
ADVANCED_GROUPS = [
    # Cứu chữ keeps its switch here: unlike fcitx5, nothing turned it back on for those who
    # turned it off.
    (
        FIXING_GROUP,
        [
            "GuessDiacritics",
            "AutoNonVnRestore",
            "PreferEnglish",
            "DropExtraKeys",
            "RetoneSelection",
            "LockWordModifier",
            "RetypeAfterSwitch",
        ],
    ),
    (
        MODE_GROUP,
        ["DirectTyping", "OutputCharset"],
    ),
    (LISTS_GROUP, []),
    (OTHER_GROUP, ["DoubleHyphenToEmDash", "UiLanguage"]),
]
# Below the apps on the Per app page, as in fcitx5.
KEYS_GROUP = N_("Keys")
MENU_GROUP = N_("Also shown in the mode menu")
MENU_LINE = N_("Turns nothing on by itself. Open the menu in an app to turn one on there.")
PER_APP_GROUPS = [
    (KEYS_GROUP, ["ModeMenuKey", "ToggleScope"]),
    (MENU_GROUP, list(MODE_SWITCHES)),
]
ADVANCED_LINE = N_("Settings you seldom need. Search finds every one of them.")
# Rows that open a page of their own, as (page name, button, hint): the lists need the room.
PAGE_LINKS = {
    LISTS_GROUP: [
        (
            "dictionary",
            N_("Custom dictionary…"),
            N_("Words Auto Restore leaves as you type them, such as names."),
        ),
        ("keymap", N_("Custom keymap…"), N_("Choose which key gives which mark.")),
    ],
}
# The Convert page, as in fcitx5.
CONVERT_CHARSETS = N_("Charsets")
CONVERT_GROUPS = [
    (N_("Hotkey"), ["ConvertKey"]),
    (CONVERT_CHARSETS, ["ConvertFrom", "ConvertTo"]),
    (N_("After converting"), ["ConvertStripDiacritics", "ConvertCase"]),
]
MACRO_SWITCHES = ["EnableMacro"]
CHAT_SHORTHAND_SWITCHES = ["ChatShorthand", "ChatShorthandInTerminals"]
# Pages that went, and the settings they held: search finds those by the old page's name.
OLD_PAGE_NAMES = {
    N_("Word guessing"): ("GuessDiacritics", "FixTypos", "LearnDiacritics"),
}
# Words people search a setting by that its title does not hold; each is found in both languages.
SEARCH_WORDS = {
    "ToggleKey": [N_("English"), N_("Vietnamese")],
    "DirectTyping": [N_("Sen"), N_("Preedit")],
    # The Vietnamese titles these two had, for people following an older guide.
    "AutoNonVnRestore": [N_("Spelling"), N_("English"), "Tự khôi phục từ gõ sai"],
    "PreferEnglish": [N_("Spelling")],
    "DropExtraKeys": [N_("Spelling")],
    "FixMisspellings": [N_("Spelling")],
    "FixTypos": [N_("Spelling"), "Sửa chữ gõ sai"],
    "EnableDictionary": [N_("Spelling")],
    "EnableMacro": ["macro"],
    "EnableCustomKeymap": ["Custom", N_("Keymap")],
    "UiLanguage": [N_("Appearance")],
}
# Choices nearly every setting has, so finding a setting by them would find them all.
COMMON_CHOICES = ("Disabled", "None")
# Settings that do nothing unless another one holds True; their rows go grey, as in fcitx5.
# A tuple names settings of which any one will do.
DEPENDS = {
    "ChatShorthandInTerminals": "ChatShorthand",
    "PreferEnglish": "AutoNonVnRestore",
    "DropExtraKeys": "AutoNonVnRestore",
    "TimeFormat": "EnableMacro",
    "DateFormat": "EnableMacro",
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
    "UiLanguage": UI_LANGUAGES,
    "W2U": POSITIONS,
    "BracketTransform": POSITIONS,
    "TimeFormat": TIME_FORMATS,
    "DateFormat": DATE_FORMATS,
    "ConvertKey": CONVERT_KEYS,
    "ConvertCase": CONVERT_CASES,
}


# Settings the engine still reads and writes but the window no longer shows, as in fcitx5; they can be
# changed in ngosen.conf.
HIDDEN_SETTINGS = (
    "ModernStyle",
    "FreeMarking",
    "CapitalizeMacro",
    "RawWordAfterSlash",
    "EnableMacroInOffMode",
    "GuessInTerminals",
)


def group_size(count):
    return _("1 setting") if count == 1 else _("{} settings").format(count)


def is_switch(key):
    return key not in CHOICES and key not in ("InputMethod", *CHARSET_KEYS)


def on_off_label(value):
    """An older version could set Shift or Alt, which stays until the box is ticked again."""
    held = value if value in ("Shift", "Alt") else "Ctrl"
    return _("Tap {key} to keep the word as typed").format(key=held)


def controllers(key):
    """The settings key needs one of to do anything; none when it needs no other."""
    needed = DEPENDS.get(key, ())
    return (needed,) if isinstance(needed, str) else needed


# A key with symbols, as `>=` for ≥ or `g.h` for GitHub, is replaced once typed at a word start, as
# the engine ends a word at each symbol; its letters are the plain keys typed. In macro files a colon
# parts key from text, and a line beginning with # or ; is a comment.
KEY_SYMBOLS = frozenset(",;.\"'!?<>=+-*/\\_~`@#$%^&(){}[]|")


INVALID_MACRO_KEY = N_(
    "A macro key is either letters and digits, or keyboard symbols such as >= that may mix with plain letters and digits, as in g.h. It has no spaces or colons and cannot begin with # or ;."
)


def valid_macro_key(key):
    """Letters and digits, or keyboard symbols with plain letters, as the fcitx5 edition allows."""
    if not key or key.startswith(("#", ";")):
        return False
    if key.isalnum():
        return True
    typed = all(c in KEY_SYMBOLS or (c.isascii() and c.isalnum()) for c in key)
    return typed and any(c in KEY_SYMBOLS for c in key)
