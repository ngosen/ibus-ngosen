---
name: Ngó Sen for IBus settings
description: A plain libadwaita window with the Ngó Sen marks.
typography:
  typed:
    fontSize: "17px"
  everything: "system font (libadwaita default)"
---

# Design: Ngó Sen for IBus settings window

The window is a GNOME app first: stock libadwaita widgets, light and dark from the system. Ngó Sen
shows itself in four places only: enamel as the accent colour, the icon, which stands with the name at the
top of the sidebar, the About page, and typed text in larger text, as in the fcitx5 edition's settings
window (its `DESIGN.md`). Pages are listed in a sidebar, so their
Vietnamese names are never cut.

## Rules

1. **Stock widgets.** `AdwPreferencesPage` with `AdwSwitchRow`, `AdwComboRow` and `AdwEntryRow`. The
   only CSS is a larger font size on the text of `.typed` entries, no background of its own for a
   text box inside a row (`.inline`) and the enamel accent of the fcitx5 edition
   (`settings/ngosen_settings/brand.py`), set at user
   priority so a theming tool's `gtk.css` does not replace it. No other custom colours.
2. **Changes save at once.** No OK or Apply. Each change writes the file and shows an `AdwToast`
   "Đã lưu “<setting>”." with "Hoàn tác", which puts back the file as it was before that change.
   One toast at a time.
3. **One name per setting in both editions.** Labels and hints use the fcitx5 edition's English
   strings, and their Vietnamese must match its `po/vi.po` (`misc/check-translations.py`). The file
   keeps the key names of `ngosen.conf`, and keys the window does not know stay in the file.
4. **The engine is the source of truth.** The window asks `ibus-engine-ngosen --print-settings` for the
   values it types with, and `--list-input-methods`/`--list-charsets` for the names it accepts, so
   defaults are not written down twice.
5. **Vietnamese UI**, whatever the desktop language is, as in the fcitx5 edition.
6. **No bundled font.** Everything uses the system font, as the fcitx5 edition does; some monospace
   fonts misplace stacked tone marks.

## Layout

- An `AdwNavigationSplitView`: the sidebar lists the eight pages in the fcitx5 edition's order (Gõ
  chữ, Gõ nhanh, Nâng cao, Theo từng app, Chuyển mã, Có gì mới & mẹo, Kiểm tra máy, Giới thiệu), with
  the number of steps left next to Kiểm tra máy; the page's header shows its name and holds the menu
  (Sao lưu, Khôi phục, Đưa về mặc định). Below 700sp wide only one side shows, with a back button to the list.
- Gõ chữ, as the fcitx5 edition's Typing page: a line saying whether Ngó Sen runs, from the steps of
  Kiểm tra máy (IBus knows the engine and an input source lists it, whatever the English/Vietnamese state)
  and opening Kiểm tra máy on a click. The check runs when the window opens and from Kiểm tra máy, not again
  when the page shows, since it can wait on IBus. When IBus listed no engine the line
  claims nothing and the row reads only "Gõ bị sai ở một app?". When it does not run, the line carries a
  warning icon and reads "Xem cách sửa." underneath. Then a tip; Kiểu gõ (with a
  keys-to-result example such as `vieetj → việt`), Phím chuyển Anh/Việt; then Sửa lỗi gõ; Học, with a row
  that opens Chữ đã học (what Đoán dấu learned and the words it changes, with a back button); and the
  Gõ thử field last, below the settings it tests. The engine is asked for what it learned once the main loop runs
  after the page shows, never while the window is built, and an engine that does not answer holds
  the window at most once per cooldown. `--page
  guessing`, the old Đoán chữ page, opens Học từ chữ bạn gõ, and search finds its settings by that name.
- A long hint shows its first sentences, with a "Tìm hiểu thêm" button that shows the rest in place.
- Nâng cao, as the fcitx5 edition's Advanced page: groups start folded with their number of
  settings, and search opens the group it finds. Khác, last and not folded, holds what would be
  groups of one: Hai gạch nối thành gạch dài and Ngôn ngữ giao diện. Rows in "Từ điển và sơ đồ phím"
  open the Từ điển & sơ đồ phím tabs, with a back button in the header. Those tabs
  start with a "Chưa có tác dụng" line naming what to turn on while they are not in use.
- Gõ nhanh, as the fcitx5 edition's Quick typing page: a line with about how many fewer keys the
  settings below take (Telex and VNI only); Gõ tắt with its switches and $TIME/$DATE formats, the
  chat abbreviations with their list, the macro files, then Gõ tắt của bạn: two entries and a Thêm
  button (Cập nhật when the abbreviation exists) right above a searchable list (click a row to edit it,
  the bin to remove it). "Soạn mẫu nhiều dòng" above the list opens the macros with room for texts of
  several lines, with a back button: the list on the left, the abbreviation, text and Dùng khi of the one
  picked on the right, one at a time below 520sp. A template is saved once it is whole and left, not on
  each key; one that cannot be saved says why, and closing the window over it asks first. A text of
  several lines pasted into the one-line entry goes there too.
  Then come "Phím gõ", "Gõ ngắn" and "Dấu câu và viết hoa". `--page macros` opens this page.
- Theo từng app, as the fcitx5 edition's: one folded row per app, by its name in the installed `.desktop`
  files, that opens to its mode, input method, charset, switches and what the switch key remembered. The
  window writes the files itself and the engine reads them again, so it works with no engine running. "Thêm
  app…" asks the engine which apps were typed in, in memory only; an older engine, one that does not
  run and a missing GNOME portal each say what to do. Below the apps: the key that opens the menu, what the switch
  key applies to, and the extras the menu also shows.
- Có gì mới & mẹo: the newest version, the tips, then the earlier versions folded in one row.
- Kiểm tra máy: the setup steps, each with a fix where the window can do it, and the report to send or copy,
  as rows so the page fits a narrow window. Only a fix gets the accent colour.
- Search also finds a setting by the names of its choices and the words in `options.SEARCH_WORDS`, and the
  commands of the window menu. An entry that cannot be added says why in a row under it.
- Giới thiệu, the last sidebar entry: the large icon and name, the version, the source link, a
  feature request button, the credit line and the licence, as the fcitx5 edition's About page;
  below them "Có ở bản fcitx5": what the GNOME edition does not have, a row that shows the fcitx5
  install command to copy (the window never runs it), and a link to Ngó Sen đầy đủ.

## Opening the window

GNOME Settings › Keyboard › "Tiếng Việt (Ngó Sen)" › Preferences opens `ibus-setup-ngosen.desktop`
(gnome-control-center looks it up by the engine name). Its `StartupWMClass` is the app id
`io.github.ngosen.IBusNgoSen`, so GNOME Shell shows the window with the right icon. Other IBus panels
use `<setup>` in `ngosen.xml`.
