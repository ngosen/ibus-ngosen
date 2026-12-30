# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Ngó Sen look: enamel as the accent and larger typed text, in the system font."""

from gi.repository import Adw, Gdk, Gtk

# The fcitx5 edition's enamel, for a light and a dark window.
ENAMEL = ("#1c6b5f", "#247b6c")
ON_ENAMEL = "#f0f5ee"
# As text or a focus ring a dark window needs a lighter shade.
ENAMEL_TEXT = ("#1c6b5f", "#5fb8a6")

# Some monospace fallbacks misplace stacked tone marks, so the system font is used as it is.
MARKS = """
.typed text, .typed.inline { font-size: 17px; }
.inline, .inline text { background: transparent; }
.wordmark { font-size: 26px; }
.mode-button:checked { background: %(bg)s; color: %(fg)s; }
"""


def css(dark, adw_minor):
    colors = {"bg": ENAMEL[dark], "fg": ON_ENAMEL, "text": ENAMEL_TEXT[dark]}
    # libadwaita 1.6 moved its colours to CSS variables; 1.5 still reads named colours.
    if adw_minor >= 6:
        accent = (
            ":root { --accent-bg-color: %(bg)s; --accent-fg-color: %(fg)s;"
            " --accent-color: %(text)s; }"
        )
    else:
        accent = (
            "@define-color accent_bg_color %(bg)s;\n"
            "@define-color accent_fg_color %(fg)s;\n"
            "@define-color accent_color %(text)s;"
        )
    return (accent + MARKS) % colors


def install_css():
    """Applies the look now and again whenever the window turns light or dark."""
    provider = Gtk.CssProvider()
    # Theming tools set the accent in ~/.config/gtk-4.0/gtk.css, read at user priority.
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER
    )
    style = Adw.StyleManager.get_default()

    def apply(*_args):
        provider.load_from_string(css(bool(style.get_dark()), Adw.get_minor_version()))

    style.connect("notify::dark", apply)
    apply()
    return provider
