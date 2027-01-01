# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import subprocess
import sys
from datetime import datetime

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("PangoCairo", "1.0")

from gi.repository import Adw, Gio, GLib, Gtk, Pango  # noqa: E402,F401

from . import (  # noqa: E402
    advanced,
    backup,
    bian_page,
    brand,
    check_page,
    convert,
    defaults,
    i18n,
    ini,
    keys,
    learned_page,
    macro_file,
    macro_templates,
    macro_templates_page,
    options,
    page_status,
    pages,
    per_app,
    per_app_list,
    per_app_page,
    quick,
    search,
    typing_page,
    whats_new,
)
from .i18n import _  # noqa: E402
from .learned import Asker  # noqa: E402
from .store import Engine, Store, read_text  # noqa: E402

APP_ID = "io.github.ngosen.IBusNgoSen"
# Pages that became a group of another, for --page and for links from older versions.
OLD_PAGES = {"modes": ("advanced", options.MODE_GROUP)}
# Pages that became part of another; the engine still opens the macros by this name.
PAGE_ALIASES = {"macros": "quick"}
# Pages that went, opened at the setting their name stands for now. The engine's notice about
# learning opens "guessing".
OLD_SETTINGS = {"guessing": "LearnDiacritics"}
# A file dialog the user closed; older GTK has no CANCELLED.
CLOSED_DIALOG = [
    getattr(Gtk.DialogError, name)
    for name in ("DISMISSED", "CANCELLED")
    if hasattr(Gtk.DialogError, name)
]


class Window(Adw.ApplicationWindow):
    def __init__(self, app, store, names, version, sources=None, engine=None, ask=None):
        super().__init__(application=app, title="Ngó Sen", default_width=800, default_height=720)
        self.store = store
        self.engine = engine
        self.toast = None
        self.check_tab = None
        self.check_badge = None
        self.bian_listed = False
        sources = sources or check_page.GnomeSources()
        self.rows = pages.SettingRows(
            store, names, self.save, lambda: keys.gnome_chords(*sources.gnome_keys())
        )
        # Asks the running engine what it learned; the tests pass their own.
        ask = ask or Asker()
        self.ask = ask
        self.chat_shorthand = quick.ChatShorthandGroup(self.rows, ask, self.say)
        files = (self.choose_macro_export, self.choose_macro_import, self.take_file_macros)
        self.quick = quick.QuickPage(
            store,
            self.rows,
            lambda page: pages.MacroPage(
                store,
                self.rows,
                self.save_macros,
                files,
                page,
                self.chat_shorthand.group,
                self._open_templates,
            ),
        )
        self.macros = self.quick.macros
        self.templates = macro_templates_page.MacroTemplatesPage(
            TemplateStore(store, self._put_macros),
            self.choose_macro_import,
            self.choose_macro_export,
        )
        self.quick.page.connect("map", lambda _page: self.chat_shorthand.show())
        self.dictionary = pages.DictionaryPage(store, self.rows, self.save_words)
        self.keymap = pages.KeymapPage(store, self.rows, self.save_keymap)
        self.per_app = per_app_page.PerAppPage(
            per_app_list.PerAppList(store, names, ask),
            self.notify,
            self._refresh_apps,
            lambda: self.show_page("check"),
        )
        self.check = check_page.CheckPage(
            sources,
            version,
            self.notify,
            self._count,
            self._direct_typing,
            backup.Paths(store).app_modes,
            self._toggle_key,
            store.folder,
            self._output_charset,
        )

        self.stack = stack = Adw.ViewStack()
        self.typing = typing_page.TypingPage(
            self.rows,
            ask,
            whats_new.random_tip(),
            self.show_tips,
            lambda: self.show_page("check"),
            lambda: self.show_page("learned"),
            lambda: self.show_page("bian"),
        )
        self.bian = bian_page.BianPage(store, self.rows)
        self.learned = learned_page.LearnedPage(
            ask, self.say, (self.choose_learned_export, self.choose_learned_import)
        )
        self.typing.page.connect("map", lambda _page: self._typing_shown())
        self.advanced = advanced.AdvancedPage(
            store, self.rows, self.show_page, self.open_setting, self.teencode_off
        )
        self.modes = self.advanced.modes
        self.teencode = self.advanced.teencode
        self.convert = convert.ConvertPage(self.rows, self.convert_text, self.swap_charsets)
        self.whats_new = whats_new.WhatsNewPage(
            self.open_setting,
            self.show_page,
            {
                "convert": self.convert.page.get_title(),
                "macros": self.quick.page.get_title(),
                "per-app": self.per_app.page.get_title(),
                "check": self.check.page.get_title(),
                "learned": self.learned.page.get_title(),
            },
        )
        self.about = pages.about_page(
            version, pages.fcitx5_group(self._show, self.choose_backup_file)
        )
        self.named_pages = {
            "typing": self.typing.page,
            "bian": self.bian.page,
            "quick": self.quick.page,
            "advanced": self.advanced.page,
            "per-app": self.per_app.page,
            "convert": self.convert.page,
            "whats-new": self.whats_new.page,
            "check": self.check.page,
            "about": self.about,
        }
        for page in self.named_pages.values():
            tab = stack.add_titled_with_icon(page, None, page.get_title(), page.get_icon_name())
            if page is self.check.page:
                self.check_tab = tab
        self.side_pages = list(self.named_pages.values())
        # Opened from a row of Advanced, with a back button to it, as in the fcitx5 edition.
        self.tab_holder = {}
        self.parents = {}
        self._tabs(self.dictionary.page, self.keymap.page)
        stack.add_titled(self.learned.page, None, self.learned.page.get_title())
        self.parents[self.learned.page] = self.typing.page
        self.named_pages["learned"] = self.learned.page
        stack.add_titled(self.templates.page, None, _("Your macros"))
        # Not the page's unmap: newer libadwaita also sends one while it first lays the page out.
        stack.connect("notify::visible-child", self._leave_templates)
        self.parents[self.templates.page] = self.quick.page
        self.named_pages["templates"] = self.templates.page
        for name, page, title in (
            ("dictionary", self.dictionary.page, _("Dictionary & keymap")),
            ("keymap", self.keymap.page, _("Dictionary & keymap")),
        ):
            self.named_pages[name] = page
            shown = self.tab_holder.get(page, page)
            if shown not in self.parents:
                stack.add_titled(shown, None, title)
                self.parents[shown] = self.advanced.page
        # The check page lists findings, not settings.
        self.search_pages = [
            self.typing.page,
            self.learned.page,
            self.bian.page,
            self.quick.page,
            self.advanced.page,
            self.convert.page,
            self.dictionary.page,
            self.keymap.page,
            # Holds the way to the fcitx5 edition, which search found on the Typing page before.
            self.about,
        ]
        # Header tabs cut the longer Vietnamese page names; a sidebar has room for them.
        self.split = Adw.NavigationSplitView(
            sidebar=self._sidebar_page(version), content=self._content_page()
        )
        self._name_old_pages()
        self._count(len(self.check.findings))
        stack.connect("notify::visible-child", self._page_shown)
        self._page_shown(stack, None)
        self.toasts = Adw.ToastOverlay(child=self.split)
        self.set_content(self.toasts)

        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 700sp"))
        narrow.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(narrow)
        # The engine's menu can switch teencode for an app while another window has the focus.
        self.connect("notify::is-active", lambda w, _p: w.is_active() and w._came_back())
        self.connect("close-request", self._on_close)
        self.refresh()

    def _name_old_pages(self):
        # Search finds a setting by the name of the page it was on.
        for name, moved in options.OLD_PAGE_NAMES.items():
            for key in moved:
                self.rows.rows[key].old_page = _(name)

    def _typing_shown(self):
        # The check may block on IBus, so it is not run again here.
        self._show_running()

    def _show_running(self):
        page = getattr(self, "typing", None)
        if page is not None:
            method = self.store.values.get("InputMethod", "")
            facts = self.check.facts
            page.show_running(page_status.running_line(facts, method), page_status.stopped(facts))

    def _sidebar_page(self, version):
        self.sidebar = pages.PageList()
        for page in self.side_pages:
            self.sidebar.append(self._sidebar_row(self.stack.get_page(page)))
        self.sidebar.connect("row-selected", self._page_selected)
        # Clicking the row already shown still opens it when the split view is collapsed, and
        # brings back Advanced from a page opened from it.
        self.sidebar.connect("row-activated", lambda _l, row: self._page_activated(row))
        self.results = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.results.connect("row-activated", lambda _l, row: self.open_result(row))
        self.side_stack = Gtk.Stack()
        self.side_stack.add_named(Gtk.ScrolledWindow(child=self.sidebar), "pages")
        self.side_stack.add_named(Gtk.ScrolledWindow(child=self.results), "results")
        self.search_entry = Gtk.SearchEntry(
            placeholder_text=_("Search settings"), margin_start=8, margin_end=8, margin_bottom=6
        )
        self.search_entry.connect("search-changed", self._on_search)
        self.search_entry.connect("activate", self._open_first_result)
        find = Gtk.ShortcutController(scope=Gtk.ShortcutScope.MANAGED)
        find.add_shortcut(
            Gtk.Shortcut(
                trigger=Gtk.ShortcutTrigger.parse_string("<Control>f"),
                action=Gtk.CallbackAction.new(lambda *_a: self.focus_search()),
            )
        )
        self.add_controller(find)
        # The marks stand where the fcitx5 edition has them; the title would repeat the name.
        header = Adw.HeaderBar(show_title=False)
        mark = Gtk.Box(spacing=8)
        mark.append(Gtk.Image(icon_name=pages.LOGO, pixel_size=28))
        mark.append(Gtk.Label(label="Ngó Sen", css_classes=["wordmark"]))
        header.pack_start(mark)
        view = Adw.ToolbarView(content=self.side_stack)
        view.add_top_bar(header)
        view.add_top_bar(self.search_entry)
        return Adw.NavigationPage(title="Ngó Sen", child=view)

    def _on_search(self, entry):
        self.results.remove_all()
        text = entry.get_text()
        self.side_stack.set_visible_child_name("results" if text.strip() else "pages")
        if not text.strip():
            return
        for title, row, page in search.find(self.search_pages, text):
            self._add_result(title, page.get_title()).found = (row, page)
        # Per app lists the user's apps, so it has no setting to be found by.
        title = self.per_app.page.get_title()
        if all(word in search.fold(title) for word in search.fold(text).split()):
            self._add_result(title, "").page = self.per_app.page
        for title, name in search.find_commands(self.commands, text):
            self._add_result(title, _("Menu")).command = name
        if self.results.get_row_at_index(0) is None:
            empty = Gtk.ListBoxRow(activatable=False, selectable=False)
            empty.set_child(Gtk.Label(label=_("No settings found"), css_classes=["dim-label"]))
            self.results.append(empty)

    def _add_result(self, title, where):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=4, margin_bottom=4)
        box.append(Gtk.Label(label=title, xalign=0, wrap=True))
        if where:
            box.append(Gtk.Label(label=where, xalign=0, css_classes=["dim-label"]))
        result = Gtk.ListBoxRow(child=box)
        self.results.append(result)
        return result

    def focus_search(self):
        # A narrow window shows the page alone, so the search field has to be brought back.
        self.split.set_show_content(False)
        self.search_entry.grab_focus()
        return True

    def _open_first_result(self, entry):
        # Results follow typing after a short delay; Enter must not open the previous query's.
        self._on_search(entry)
        first = self.results.get_row_at_index(0)
        if first is not None:
            self.open_result(first)

    def open_result(self, result):
        """Shows the page holding a found row and puts the focus on it, or runs a menu command."""
        command, page = getattr(result, "command", None), getattr(result, "page", None)
        if command is None and page is None and not hasattr(result, "found"):
            return
        self.search_entry.set_text("")
        self.side_stack.set_visible_child_name("pages")
        if page is not None:
            self.stack.set_visible_child(page)
            self.split.set_show_content(True)
            return
        if command is not None:
            self.activate_action(f"win.{command}", None)
            return
        row, page = result.found
        self._show_row(page, row)

    def _tabs(self, *pages):
        """Pages that share an entry, as tabs."""
        self.list_tabs = Adw.ViewStack(vexpand=True)
        for page in pages:
            self.list_tabs.add_titled_with_icon(page, None, page.get_title(), page.get_icon_name())
        switcher = Adw.ViewSwitcher(
            stack=self.list_tabs,
            policy=Adw.ViewSwitcherPolicy.WIDE,
            halign=Gtk.Align.CENTER,
            margin_top=6,
        )
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(switcher)
        box.append(self.list_tabs)
        for page in pages:
            self.tab_holder[page] = box
        return box

    def _open_page(self, page):
        """Shows a page, opening its tab first when it is one."""
        holder = self.tab_holder.get(page)
        if holder is not None:
            self.list_tabs.set_visible_child(page)
            page = holder
        self.stack.set_visible_child(page)
        self.split.set_show_content(True)

    def _leave_templates(self, stack, _property):
        if stack.get_visible_child() is not self.templates.page:
            self.templates.leave()

    def _open_templates(self):
        self.templates.show_list()
        self._open_page(self.templates.page)
        return self.templates

    def _go_back(self):
        shown = self.shown_page()
        if shown is not self.templates.page:
            self._open_page(self.parents[shown])
        elif not self.templates.back():
            self._show_row(self.quick.page, self.macros.templates_row)

    def _on_close(self, _window):
        """Asks before closing over a template that could not be saved."""
        unsaved = self.templates.unsaved_keys()
        if not unsaved:
            return False
        dialog = Adw.AlertDialog(
            heading=_("Templates not saved"), body=macro_templates.unsaved_text(unsaved)
        )
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("close", _("Close _without saving"))
        dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect(
            "response",
            lambda _d, answer: (
                self.destroy() if answer == "close" else self._open_page(self.templates.page)
            ),
        )
        dialog.present(self)
        return True

    def visible_page(self):
        """The page on screen, the tab when the entry holds tabs."""
        shown = self.stack.get_visible_child()
        if shown in self.tab_holder.values():
            return self.list_tabs.get_visible_child()
        return shown

    def _show_bian(self):
        """Lists the BiAn page while anything types BiAn, and says elsewhere what BiAn leaves out."""
        value_of = self.store.values.get
        own_methods = [app.get(per_app.METHOD) for app in self.per_app.list.found.values()]
        used = page_status.types_bian(value_of, own_methods)
        index = self.side_pages.index(self.bian.page)
        self.sidebar.get_row_at_index(index).set_visible(used)
        self.typing.bian_row.set_visible(value_of("InputMethod") == "BiAn")
        self.bian.refresh()
        for name, page in (
            ("typing", self.typing),
            ("quick", self.quick),
            ("advanced", self.advanced),
        ):
            page.bian_note.show(page_status.bian_line(value_of, name))
        if not used and self.shown_page() is self.bian.page:
            self.stack.set_visible_child(self.typing.page)
        self.bian_listed = used

    def _show_row(self, page, row):
        # Its settings do nothing before BiAn is chosen.
        if page is self.bian.page and not self.bian_listed:
            page, row = self.typing.page, self.rows.rows["InputMethod"]
        self._open_page(page)
        search.focus_when_opened(row)

    def open_setting(self, key):
        row = self.rows.rows.get(key)
        if row is None:
            return False
        self._show_row(row.get_ancestor(Adw.PreferencesPage), row)
        return True

    def show_page(self, name):
        """Shows the named page; a name this window does not have is ignored."""
        name = PAGE_ALIASES.get(name, name)
        if name in OLD_SETTINGS:
            self.open_setting(OLD_SETTINGS[name])
        elif name in OLD_PAGES:
            page, group = OLD_PAGES[name]
            self._show_row(self.named_pages[page], self.advanced.open_fold(group))
        elif name == "bian" and not self.bian_listed:
            self.open_setting("InputMethod")
        elif name in self.named_pages:
            self._open_page(self.named_pages[name])

    def show_tips(self):
        # Scrolling follows the focus, so focusing the first tip brings the list into view.
        self._show_row(self.whats_new.page, self.whats_new.tip_rows[0])

    def _sidebar_row(self, tab):
        box = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        box.append(Gtk.Image(icon_name=tab.get_icon_name()))
        # A long page name gives way to the count beside it.
        box.append(
            Gtk.Label(
                label=tab.get_title(), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END
            )
        )
        badge = Gtk.Label(css_classes=["numeric", "accent"], visible=False)
        box.append(badge)
        if tab is self.check_tab:
            self.check_badge = badge
        return Gtk.ListBoxRow(child=box)

    def _content_page(self):
        view = Adw.ToolbarView(content=self.stack)
        header = self.header = Adw.HeaderBar()
        # Shown on a page opened from a row of another, to go back to that one.
        self.back = Gtk.Button(
            icon_name="go-previous-symbolic", tooltip_text=_("Back"), visible=False
        )
        self.back.connect("clicked", lambda _b: self._go_back())
        header.pack_start(self.back)
        header.pack_end(self._menu())
        view.add_top_bar(header)
        self.content = Adw.NavigationPage(title="", child=view)
        return self.content

    def _page_selected(self, _sidebar, row):
        if row is None:
            return
        page = self.side_pages[row.get_index()]
        # Selecting the row of Advanced while one of its pages shows keeps that page.
        if self.parents.get(self.shown_page()) is not page:
            self.stack.set_visible_child(page)
        # A narrow window shows one side alone; the arrow keys and Tab have to stay in this one.
        if not self.split.get_collapsed():
            self.split.set_show_content(True)

    def _page_activated(self, row):
        self.stack.set_visible_child(self.side_pages[row.get_index()])
        self.split.set_show_content(True)

    def shown_page(self):
        """The child of the page stack on screen: a page, or the tabs that hold one."""
        return self.stack.get_visible_child()

    def _page_shown(self, stack, _param):
        shown = stack.get_visible_child()
        self.content.set_title(stack.get_page(shown).get_title())
        parent = self.parents.get(shown)
        self.back.set_visible(parent is not None)
        # One arrow at a time: a narrow window has its own to the list of pages.
        self.header.set_show_back_button(parent is None)
        # The sidebar keeps the entry a page was opened from.
        index = self.side_pages.index(parent or shown)
        self.sidebar.select_row(self.sidebar.get_row_at_index(index))

    def refresh(self):
        self.rows.refresh()
        self.quick.show_savings()
        self.macros.refresh()
        self.templates.refresh()
        self.dictionary.refresh()
        self.keymap.refresh()
        self.teencode.refresh()
        self.per_app.refresh()
        self.modes.refresh()
        self.modes.refresh_apps()
        self.convert.refresh()
        self._show_bian()
        self._show_running()
        # An undo or a restore may change the charset the Check page notes.
        facts = getattr(self.check, "facts", None)
        if facts is not None and facts.output_charset != self._output_charset():
            self.check.run()

    def _came_back(self):
        self._refresh_apps()
        # The user may have come back from the app to add.
        self.per_app.look()

    def _refresh_apps(self):
        self.store.reload_app_lists()
        self.teencode.refresh()
        self.per_app.refresh()
        self.modes.refresh_apps()
        self._show_bian()

    def save(self, key, value):
        self._write(lambda: self.store.set(key, value), _(options.LABELS[key]))
        self.quick.show_savings()
        # A switch leaves the mode menu while the settings it needs are off.
        self.modes.refresh()
        # The hint shows these settings.
        if key in ("ModeMenuKey", "ShowModeTeencode"):
            self.teencode.refresh()
        if key in ("DirectTyping", "OutputCharset"):
            self.check.run()
        if key in convert.SETTING_KEYS:
            self.convert.refresh()
        self.dictionary.refresh_status()
        self.keymap.refresh_status()
        self._show_bian()
        if key == "InputMethod":
            self._show_running()
            self.rows.show_method_hints()

    def swap_charsets(self, values):
        self._write(lambda: self.store.set_values(values), _("Charsets"))
        self.refresh()

    def convert_text(self, text):
        values = self.store.values
        try:
            converted = self.engine.convert_text(
                text,
                values.get("ConvertFrom", ""),
                values.get("ConvertTo", ""),
                convert.case_index(values.get("ConvertCase", "")),
                values.get("ConvertStripDiacritics") == "True",
            )
        except (AttributeError, OSError, subprocess.SubprocessError):
            return None, _("Cannot run the engine to convert.")
        if converted is None:
            return None, _("The engine does not know one of these charsets.")
        return converted, None

    def _toggle_key(self):
        # As the engine read it: keys it cannot parse are left out.
        return bool(self.store.values.get("ToggleKey", "").strip())

    def _output_charset(self):
        # The engine's menu saves the charset itself, as it does the mode.
        saved = ini.parse(read_text(self.store.settings_file) or "")[0]
        return saved.get("OutputCharset", self.store.values.get("OutputCharset", "Unicode"))

    def _direct_typing(self):
        # The engine saves the mode itself when it is picked from its menu.
        saved = ini.parse(read_text(self.store.settings_file) or "")[0]
        return saved.get("DirectTyping", self.store.values.get("DirectTyping")) == "True"

    def save_macros(self, macros, _key, scopes=None):
        saved = self._write(lambda: self.store.set_macros(macros, scopes) or True, _("Macro"))
        self.macros.refresh()
        self.templates.refresh()
        return saved

    def choose_macro_export(self):
        dialog = self._file_dialog(_("Save Macros to a File"), _(macro_file.FILTER_NAME), "txt")
        dialog.set_initial_name(macro_file.FILE_NAME)
        dialog.save(self, None, self._on_file, dialog.save_finish, self.export_macros)

    def choose_macro_import(self):
        dialog = self._file_dialog(_("Add Macros From a File"), _(macro_file.FILTER_NAME), "txt")
        dialog.open(self, None, self._on_file, dialog.open_finish, self.import_macros)

    def choose_learned_export(self):
        dialog = self._file_dialog(_("Save What Đoán dấu Learned"), _("JSON Backup (*.json)"))
        dialog.set_initial_name(f"ngosen-learned-{datetime.now():%Y%m%d-%H%M%S}.json")
        dialog.save(
            self, None, self._on_file, dialog.save_finish, self.learned.learned_words.export_to
        )

    def choose_learned_import(self):
        dialog = self._file_dialog(_("Add Learned Words From a File"), _("JSON Backup (*.json)"))
        dialog.open(
            self, None, self._on_file, dialog.open_finish, self.learned.learned_words.import_from
        )

    def export_macros(self, path):
        try:
            macro_file.write(path, self.store.macros, self.store.macro_scopes)
        except OSError as error:
            self._show(Adw.Toast(title=macro_file.error_text(path, error), timeout=0))
            return
        name = os.path.basename(path)
        self._show(Adw.Toast(title=macro_file.saved_text(name, len(self.store.macros))))

    def import_macros(self, path):
        self.macros.show_details()
        try:
            found = macro_file.read(path)
        except (OSError, ValueError) as error:
            self._show(Adw.Toast(title=macro_file.error_text(path, error), timeout=0))
            return
        merged = macro_file.merge(self.store.macros, found.macros)
        details = macro_file.details_text(merged, found.skipped)
        if not merged.added:
            self._show(Adw.Toast(title=macro_file.nothing_new_text(path)))
        elif not self._put_macros(
            merged.macros,
            macro_file.added_text(os.path.basename(path), merged),
            {**self.store.macro_scopes, **macro_file.added_scopes(self.store.macros, found)},
        ):
            return
        self.templates.refresh()
        self.macros.show_details(details, merged.differing)
        if details and self.shown_page() is self.templates.page:
            self._show_row(self.quick.page, self.macros.details_row)

    def take_file_macros(self, differing):
        keys = [key for key, _text in differing]
        taken = macro_file.take_from_file(self.store.macros, differing)
        if self._put_macros(taken, macro_file.took_text(keys)):
            self.templates.refresh()
            self.macros.show_details()

    def _put_macros(self, macros, text, scopes=None):
        try:
            self.store.set_macros(macros, scopes)
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(error.strerror), timeout=0))
            self.refresh()
            return False
        self.macros.refresh()
        self.notify(text, self._undo_macros)
        return True

    def _undo_macros(self):
        self.macros.show_details()
        self.undo()

    def save_words(self, words):
        saved = self._write(lambda: self.store.set_words(words) or True, _("Dictionary"))
        self.dictionary.refresh()
        return saved

    def save_keymap(self, entries):
        saved = self._write(lambda: self.store.set_keymap(entries), _("Keymap"))
        self.keymap.refresh()
        return saved

    def teencode_off(self, app):
        try:
            changed = self.store.teencode_off_in(app)
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(error.strerror), timeout=0))
            changed = False
        self.teencode.refresh()
        self.modes.refresh_apps()
        if not changed:
            return
        toast = Adw.Toast(title=_("Teencode is off in {}.").format(app), button_label=_("_Undo"))
        toast.connect("button-clicked", lambda _t: self.undo())
        self._show(toast)

    def say(self, text):
        self._show(Adw.Toast(title=text))

    def _write(self, write, label):
        try:
            if not write():
                return True
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(error.strerror), timeout=0))
            self.refresh()
            return False
        toast = Adw.Toast(title=_("Saved “{}”.").format(label), button_label=_("_Undo"))
        toast.connect("button-clicked", lambda _t: self.undo())
        self._show(toast)
        return True

    def _count(self, left):
        # Called each time the check runs.
        self._show_running()
        if self.check_tab is not None:
            self.check_tab.set_badge_number(left)
            self.check_tab.set_needs_attention(left > 0)
        if self.check_badge is not None:
            self.check_badge.set_label(str(left))
            self.check_badge.set_visible(left > 0)

    def notify(self, text, undo):
        toast = Adw.Toast(title=text)
        if undo is not None:
            toast.set_button_label(_("_Undo"))
            toast.connect("button-clicked", lambda _t: undo())
        self._show(toast)

    def _show(self, toast):
        if self.toast is not None:
            self.toast.dismiss()
        self.toast = toast
        toast.set_use_markup(False)
        self.toasts.add_toast(toast)

    def undo(self):
        if not self.store.can_undo():
            return
        try:
            self.store.undo()
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(error.strerror), timeout=0))
        self.refresh()

    def _menu(self):
        backups = Gio.Menu()
        self.commands = []
        for section, label, name, run in (
            (backups, _("Back _Up…"), "backup", self.choose_backup_file),
            (backups, _("_Restore…"), "restore-backup", self.choose_restore_file),
            (backups, _("Restore defaults…"), "restore-defaults", self.confirm_defaults),
        ):
            section.append(label, f"win.{name}")
            self.commands.append((label, name))
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_args, run=run: run())
            self.add_action(action)
        menu = Gio.Menu()
        menu.append_section(None, backups)
        return Gtk.MenuButton(
            icon_name="open-menu-symbolic", menu_model=menu, tooltip_text=_("Menu")
        )

    def choose_backup_file(self):
        """Asks first whether to take what Đoán dấu learned. Unticked at first: a backup is often
        handed to others, and learned words can show what was typed."""
        dialog = Adw.AlertDialog(
            heading=_("Back Up Settings"),
            body=_(
                "What Đoán dấu learned can show sentences you typed. Leave it out of a file you"
                " give to others."
            ),
        )
        tick = Gtk.CheckButton(label=_("Include what Đoán dấu learned"))
        dialog.set_extra_child(tick)
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("export", _("Export…"))
        dialog.set_default_response("export")
        dialog.set_close_response("cancel")
        dialog.connect(
            "response",
            lambda _d, response: (
                response == "export" and self._choose_backup_path(tick.get_active())
            ),
        )
        dialog.present(self)
        return dialog

    def _choose_backup_path(self, with_learned):
        dialog = self._file_dialog(_("Back Up Settings"))
        dialog.set_initial_name(f"ngosen-backup-{datetime.now():%Y%m%d-%H%M%S}.json")
        dialog.save(
            self,
            None,
            self._on_file,
            dialog.save_finish,
            lambda path: self.export_backup(path, with_learned),
        )

    def choose_restore_file(self):
        dialog = self._file_dialog(_("Restore Settings"))
        dialog.open(self, None, self._on_file, dialog.open_finish, self.restore_backup)

    def _file_dialog(self, title, kind=None, suffix="json"):
        json_files = Gtk.FileFilter(name=kind or _("Ngó Sen backup"))
        json_files.add_suffix(suffix)
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(json_files)
        return Gtk.FileDialog(title=title, modal=True, filters=filters, default_filter=json_files)

    def _on_file(self, _dialog, result, finish, use):
        try:
            file = finish(result)
        except GLib.Error as error:
            if not any(error.matches(Gtk.dialog_error_quark(), code) for code in CLOSED_DIALOG):
                text = _("Cannot open the file dialog: {}").format(error.message)
                self._show(Adw.Toast(title=text, timeout=0))
            return
        if file is not None and file.get_path():
            use(file.get_path())

    def export_backup(self, path, with_learned=False):
        try:
            backup.export(self.engine, backup.Paths(self.store), path, self.ask, with_learned)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self._show(Adw.Toast(title=_("Cannot back up: {}").format(reason(error)), timeout=0))
            return
        self._show(Adw.Toast(title=_("Backed up to {}.").format(path)))

    def restore_backup(self, path):
        """Checks the whole file before writing; what the user would lose is asked about first."""
        try:
            data = backup.load(path)
            _changes, notes = backup.plan(
                data, backup.Paths(self.store), self.engine, self.rows.taken_keys()
            )
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self._cannot_restore(error)
            return None
        name = os.path.basename(path)
        if not notes:
            self.apply_backup(data, name)
            return None
        dialog = Adw.AlertDialog(heading=_("Restore {}?").format(name), body="\n\n".join(notes))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("restore", _("Restore"))
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect(
            "response", lambda _d, answer: answer == "restore" and self.apply_backup(data, name)
        )
        dialog.present(self)
        return dialog

    def apply_backup(self, data, name):
        try:
            # Planned again, so a change made while the dialog was open is not written over.
            changes, _notes = backup.plan(
                data, backup.Paths(self.store), self.engine, self.rows.taken_keys()
            )
            # Asked first, so an engine that does not answer stops the restore before any write.
            kept = backup.kept_shorthand(data, self.ask)
            before = backup.replace(changes)
        except backup.RestoreError as error:
            self._show(Adw.Toast(title=str(error), timeout=0))
            self._reload()
            return
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self._cannot_restore(error)
            return
        if backup.restore_kept(data, self.ask):
            toast = Adw.Toast(title=_("Restored from {}.").format(name))
        else:
            text = _(
                "Restored from {}, except the chat abbreviations turned off. Type something with"
                " Ngó Sen, then restore again."
            )
            toast = Adw.Toast(title=text.format(name), timeout=0)
        # Learned words go in only once the settings did, as Undo cannot take them out.
        note = backup.take_in_learned(data, self.ask)
        if note:
            toast.set_title(f"{toast.get_title()} {note}")
            toast.set_timeout(0)
            self.learned.refresh()
        self._reload()
        backup.engine_limited_macros(changes, backup.Paths(self.store))
        self.chat_shorthand.show()
        toast.set_button_label(_("_Undo"))
        toast.connect("button-clicked", lambda _t: self.undo_restore(before, changes, kept))
        self._show(toast)

    def confirm_defaults(self):
        try:
            body = defaults.warning(self.engine.settings(), self.engine.default_settings())
        except (OSError, subprocess.SubprocessError) as error:
            self._cannot_restore(error)
            return None
        dialog = Adw.AlertDialog(heading=_("Restore all settings to defaults?"), body=body)
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("reset", _("Defaults"))
        dialog.set_response_appearance("reset", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda _d, answer: answer == "reset" and self.restore_defaults())
        dialog.present(self)
        return dialog

    def restore_defaults(self):
        try:
            before, changes = defaults.restore(backup.Paths(self.store), self.engine)
        except backup.RestoreError as error:
            self._show(Adw.Toast(title=str(error), timeout=0))
            self._reload()
            return
        except (OSError, subprocess.SubprocessError) as error:
            self._cannot_restore(error)
            return
        self._reload()
        # Undo is the only way back from clearing whole lists, so it stays until dismissed.
        toast = Adw.Toast(title=_("Defaults restored."), button_label=_("_Undo"), timeout=0)
        toast.connect("button-clicked", lambda _t: self.undo_defaults(before, changes))
        self._show(toast)

    def undo_defaults(self, before, restored):
        try:
            skipped = defaults.undo(before, restored)
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(reason(error)), timeout=0))
            skipped = []
        if skipped:
            names = ", ".join(os.path.basename(path) for path in skipped)
            text = _("Undone, except files changed since: {}.").format(names)
            self._show(Adw.Toast(title=text, timeout=0))
        self._reload()

    def undo_restore(self, before, restored, kept=None):
        """kept holds the chat abbreviations turned off before a restore that replaced them."""
        try:
            if not backup.undo(before, restored):
                text = _("The settings changed after the restore, so nothing was undone.")
                self._show(Adw.Toast(title=text, timeout=0))
            elif kept is not None:
                self.undo_kept(kept)
        except OSError as error:
            self._show(Adw.Toast(title=_("Cannot save: {}").format(reason(error)), timeout=0))
        self._reload()

    def undo_kept(self, kept):
        """Puts back the abbreviations turned off before a restore; the files are already back."""
        if backup.restore_kept({"kept_shorthand": kept}, self.ask):
            self.chat_shorthand.show()
            return
        # The engine may just be busy, and nothing else holds the list from before.
        text = _("Undone, except the chat abbreviations turned off.")
        toast = Adw.Toast(title=text, button_label=_("_Try Again"), timeout=0)
        toast.connect("button-clicked", lambda _t: self.undo_kept(kept))
        self._show(toast)

    def _cannot_restore(self, error):
        text = _("Cannot restore: {}. Nothing was changed.").format(reason(error).rstrip("."))
        self._show(Adw.Toast(title=text, timeout=0))

    def _reload(self):
        try:
            self.store.reload(self.engine)
        except (OSError, subprocess.SubprocessError) as error:
            self._show(Adw.Toast(title=_("Cannot read the settings: {}").format(reason(error))))
        self.refresh()


class TemplateStore:
    """The saved macros as the templates page takes them; put(macros, text, scopes) saves them and
    shows the text with Undo."""

    def __init__(self, store, put):
        self.store = store
        self._put = put

    def macros(self):
        # A file written by hand may hold a key twice; the engine takes the last text.
        texts = dict(self.store.macros)
        return [macro_templates.Macro(k, v, self.store.scope_of(k)) for k, v in texts.items()]

    def put(self, macros, text):
        return self._put([m[:2] for m in macros], text, {m.key: m.scope for m in macros})


def reason(error):
    return getattr(error, "strerror", None) or str(error)


def error_window(app, message):
    window = Adw.ApplicationWindow(
        application=app, title="Ngó Sen", default_width=520, default_height=360
    )
    page = Adw.StatusPage(
        icon_name="dialog-error-symbolic", title=_("Cannot read the settings"), description=message
    )
    view = Adw.ToolbarView(content=page)
    view.add_top_bar(Adw.HeaderBar())
    window.set_content(view)
    return window


def load(engine):
    """The store and the names to offer, or a message saying why the engine did not answer."""
    try:
        names = {"InputMethod": engine.input_methods(), "OutputCharset": engine.charsets()}
        return Store(engine), names, None
    except (OSError, subprocess.SubprocessError) as error:
        return None, None, str(error)


def requested(option, argv):
    """What follows an option such as --page, as the fcitx5 settings take it."""
    if option in argv[:-1]:
        return argv[argv.index(option) + 1]
    return None


def bring_to_front(window):
    # GNOME leaves an open window behind when it asks for the focus, but raises one it is shown anew.
    if window.get_visible() and not window.is_active():
        window.set_visible(False)
        # GTK would minimize it again, once its own button had minimized it.
        window.unminimize()
    window.present()


def open_at(window, argv):
    page = requested("--page", argv)
    if page is not None and isinstance(window, Window):
        window.show_page(page)
        window.per_app.open_app(requested("--app", argv) or "")
    # Last: a dialog told to close right after its window is shown anew stays open on GNOME.
    bring_to_front(window)


def main(engine_path, localedir, version):
    i18n.setup(localedir)
    # IBus's GTK module reports this name on X11, which would be the script's.
    GLib.set_prgname(APP_ID)
    # A second launch hands its arguments to the open window, which then shows the page asked for.
    app = Adw.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def window_of(app):
        window = app.get_active_window()
        if window is None:
            brand.install_css()
            engine = Engine(os.environ.get("NGOSEN_IBUS_ENGINE", engine_path))
            store, names, error = load(engine)
            window = (
                error_window(app, error)
                if error
                else Window(app, store, names, version, engine=engine)
            )
        return window

    def command_line(app, command_line):
        open_at(window_of(app), command_line.get_arguments())
        return 0

    app.connect("activate", lambda app: bring_to_front(window_of(app)))
    app.connect("command-line", command_line)
    return app.run(sys.argv)
