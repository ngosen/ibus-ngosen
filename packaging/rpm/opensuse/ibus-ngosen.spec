# The fcitx5 edition's command names as links; build --without legacy_commands to leave them out.
%bcond_without legacy_commands
# The GNOME Shell extension; build --without shell_extension to leave it out.
%bcond_without shell_extension

Name:           ibus-ngosen
Version:        1.16.1
Release:        1
Summary:        Ngó Sen, a Vietnamese input method for IBus
License:        GPL-3.0-or-later AND LGPL-2.1-or-later AND MIT AND CC-BY-SA-4.0 AND ODC-By-1.0 AND CC0-1.0
URL:            https://github.com/ngosen/ibus-ngosen
# Release tarballs carry the ngosen submodule, which GitHub's own archives leave out.
Source0:        %{url}/releases/download/%{name}-%{version}-1/%{name}-%{version}.tar.gz

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  cargo
BuildRequires:  rust >= 1.88
BuildRequires:  pkgconfig(ibus-1.0) >= 1.5.27
BuildRequires:  python3
BuildRequires:  gettext-tools

Requires:       ibus >= 1.5.27
# The extension and the old command names are also in fcitx5-ngosen.
%if %{with shell_extension} || %{with legacy_commands}
Conflicts:      fcitx5-ngosen
%endif
# Loaded with dlopen on X11 to watch clicks and press keys, which the automatic requires miss.
Requires:       libxcb1
Requires:       libxcb-xtest0
Requires:       libxcb-xinput0
Requires:       libxcb-xfixes0
# Loaded with dlopen on Wayland to read the primary selection.
Requires:       libwayland-client0
Requires:       python3-gobject
# The settings window loads these through GObject introspection, which the automatic requires miss.
Requires:       typelib(Gtk) = 4.0
Requires:       typelib(Adw) = 1
Requires:       typelib(PangoCairo) = 1.0
Requires:       libadwaita-1-0 >= 1.5

%description
Ngó Sen types Vietnamese through IBus, the input method GNOME comes
with. It types straight into apps that report the text around the cursor and
underlines the word being typed elsewhere; the typing mode can be picked for
each app. A tap of Ctrl+Shift switches between English and Vietnamese.

%prep
%setup -q

%build
# The daemon tests need a session bus and ibus-daemon; CI runs them on every pull request.
%cmake -DNGOSEN_IBUS_DAEMON_TESTS:BOOL=OFF \
       -DNGOSEN_IBUS_LEGACY_COMMANDS:BOOL=%{?with_legacy_commands:ON}%{!?with_legacy_commands:OFF} \
       -DNGOSEN_IBUS_SHELL_EXTENSION:BOOL=%{?with_shell_extension:ON}%{!?with_shell_extension:OFF}
%cmake_build

%install
%cmake_install
%find_lang %{name}

%check
%ctest

%files -f %{name}.lang
%license LICENSE ngosen/LICENSES/CC-BY-SA-4.0.txt ngosen/LICENSES/ODC-By-1.0.txt
%{_libexecdir}/ibus-engine-ngosen
%{_libexecdir}/ibus-setup-ngosen
%{_bindir}/ibus-ngosen-check
%{_bindir}/ibus-ngosen-save-log
%{_bindir}/ibus-ngosen-toggle
%if %{with legacy_commands}
%{_bindir}/ngosen-check
%{_bindir}/ngosen-save-log
%{_bindir}/ngosen-toggle
%endif
%{_datadir}/ibus/component/ngosen.xml
%{_datadir}/ibus-ngosen/
%if %{with shell_extension}
%{_datadir}/gnome-shell/extensions/forward-keys@ngosen.github.io/
%endif
%{_datadir}/applications/ibus-setup-ngosen.desktop
%{_datadir}/metainfo/io.github.ngosen.IBusNgoSen.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/ibus-ngosen.svg
%{_datadir}/icons/hicolor/scalable/apps/io.github.ngosen.IBusNgoSen.svg
%{_prefix}/lib/environment.d/60-ibus-ngosen.conf
%config(noreplace) %{_sysconfdir}/profile.d/ibus-ngosen.sh

%changelog
* Sat Jan 02 2027 Nguyen Phi <nguyenphidt@gmail.com> - 1.16.1-1
- The ` menu in a terminal turns Vietnamese off for one program.
- The mode menu settings sit on the Per app page, as in fcitx5.
- Backspace right after a guessed or fixed word gives back what was typed.
- A tone key pressed after the space goes to the word it belongs to.
- No more flicker in Firefox, Konsole, kitty and Facebook in Chrome.
- Core ngosen-1.23.7-1.

* Fri Jan 01 2027 Nguyen Phi <nguyenphidt@gmail.com> - 1.16.0-1
- Each app can have its own input method and charset.
- The Per app page adds apps, sets each one up at once and can undo it.
- The menu opens the Per app page at the app being typed in.
- Settings opens in front when its window was behind another one.
- Choices made for Telegram are kept.
- On X11, a tone key over a selected word in Chrome retones it.
- Core ngosen-1.23.5-1.

* Thu Dec 31 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.15.0-1
- Macros of several lines have a page to write them, up to 2,000
  characters each.
- New words that were learned can be forgotten one by one; words of your
  own never fade, and all of them can be saved to a file.
- Check my machine tests one app and sets up Steam for Vietnamese.
- Holding Ctrl and tapping Shift again switches back.
- Dropping extra keys at the space can be turned off.
- Deleting back to a word in terminals and Sublime Text edits it again.
- Core ngosen-1.23.5-1.

* Sun Dec 27 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.14.0-1
- In Telex, is and if typed alone give í and ì; after an English word
  they stay English. A setting puts English first again.
- Converting a long selection no longer loses the part the app did not
  report or the part left when the focus moves.
- Macros of several lines stay as typed in terminals.
- didn't, isn't and off stay as typed.
- A flake installs it on NixOS.
- Core ngosen-1.23.0-1.

* Fri Dec 25 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.13.0-1
- Each macro can expand while typing Vietnamese, English or both.
- Deleting the space after a word and typing on changes the word as if
  never left; w or 7 turns ông into ưng.
- Capitals at the start of a sentence and of a line are two settings;
  email fields get none.
- Macros stay out of password fields, and EVKey's own macro file is
  read.
- Restarting IBus from the settings window no longer stops Vietnamese
  in games and older X11 apps on GNOME Wayland.
- Core ngosen-1.22.0-1.

* Thu Dec 24 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.12.0-1
- Mixed-up hỏi and ngã are fixed at the space; Backspace gives the
  typed word back.
- Common English words, and English names inside a sentence, stay as
  typed.
- With Teencode on, English and plain words stay as typed.
- The spelling list was rebuilt; common misspellings keep their marks.
- The settings window has shorter notes, a Learned words page, a
  better search and Per app in the left column.
- Core ngosen-1.21.0-1.

* Wed Dec 23 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.11.1-1
- With Teencode on, a word whose tone mark was changed at the end no
  longer turns back into keys on Space.
- Macros with symbols expand after Space in Sublime Text, and right
  after another expansion in Excel Online on Chrome.
- Core ngosen-1.20.2-1.

* Tue Dec 22 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.11.0-1
- The settings window has seven pages as in the fcitx5 edition:
  Typing, Quick typing and Advanced gather the settings.
- Short typing, off by default: one key for ng, nh and ch at the
  end of a word, and for đ, ph, gi and qu at the start.
- Backups keep the chat abbreviations turned off, and backups of
  Ngó Sen for Windows restore.
- The top bar menu and the mode menu have fixed items and keys.
- New installs expand macros while typing English and leave typo
  fixing, chat abbreviations and capitals off.
- Emoji suggestions, the suggestion box and sayings are gone.
- Core ngosen-1.20.1-1.

* Sat Dec 19 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.10.1-1
- The settings window shows the logo next to the name and has
  an About page, as in the fcitx5 edition.
- Core ngosen-1.18.0-1.

* Fri Dec 18 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.10.0-1
- LaTeX symbols can be turned on per app from the mode menu,
  such as \alpha for α.
- The mode menu lists Sen, the underline and Off first, then
  the switches for an app.
- The settings window gathers the mode menu on a Modes page,
  where modes can be reordered with the keyboard.
- The top bar shows V• while typing in an old charset.
- New installs capitalize the start of a sentence.
- Typo fixing leaves app names, chat words and names alone,
  and LibreOffice Calc keeps its marks with AutoInput.
- Core ngosen-1.18.0-1.

* Wed Dec 16 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.9.1-1
- Macro keys can mix letters and symbols, such as g.h.
- Word and phrase suggestions work with only learning on.
- Phrase suggestions are a switch, and the settings the fcitx5
  edition removed are gone, as there.
- Phrases turned off in fcitx5-ngosen stay off when its
  settings are imported or restored.
- Backspace after a word's space in Preedit mode no longer
  doubles the word in Firefox and LibreOffice Writer.
- Core ngosen-1.17.1-1.

* Tue Dec 15 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.9.0-1
- Macro keys can be keyboard symbols, such as >= for ≥, also
  from macro files.
- Learning words runs on its own, with Đoán dấu and fixing
  typos both off.
- Words keep their marks in Hylki with a signature below the
  cursor, also for the first letter of a word (#248).
- Core ngosen-1.17.0-1.

* Sun Dec 13 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.8.0-1
- Macros come from a Unikey, EVKey or ibus-bamboo file and are
  saved to one, on the Macro page.
- Each chat abbreviation has a switch to keep it as typed; two
  Backspace take-backs no longer stop it expanding.
- Experiment, off by default: fixing typos also fixes words two
  or three keys off, with Telex.
- Word suggestions are in the mode menu with fixing typos on and
  Đoán dấu off, as by default.
- Words keep their marks in Hylki when the signature below the
  cursor holds the letters typed (#248).
- Core ngosen-1.16.0-1.

* Fri Dec 11 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.7.1-1
- Đoán dấu is off by default, since it can change words typed
  without marks on purpose. Fixing slipped keys is its own switch,
  on by default; an upgrade keeps it as Đoán dấu was.
- An offered emoji is picked with one key: ; the first, Tab the
  second.
- On GNOME 48 and later a word still underlined is no longer lost
  when another window is clicked, and is not typed twice on a
  mutter that keeps it itself.
- In Preedit, Backspace right after a space reopens the word in
  Firefox.
- Core ngosen-1.15.3-1.

* Wed Dec 09 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.7.0-1
- Words typed without marks get them (Đoán dấu), slipped keys are
  fixed, and the words learned are shared with the fcitx5 edition.
  On by default.
- Chat abbreviations are expanded (ko becomes không). On by default.
- Word suggestions, turned on per app from the mode menu.
- The settings window has a Per app page.
- LibreOffice's X11 interface on GNOME Wayland no longer leaves old
  letters behind: GNOME Shell presses the backspaces.
- Core ngosen-1.15.1-1.

* Sat Dec 05 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.5-1
- The commands are renamed to ibus-ngosen-toggle, ibus-ngosen-check and
  ibus-ngosen-save-log, so they no longer share names with the fcitx5
  edition. The old names stay as links, so shortcuts keep working.
- Core ngosen-1.14.6-1.

* Thu Dec 03 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.4-1
- In Firefox and Chromium pages on GNOME a corrected word seldom waits long.
  Typing fast right after a BackSpace inside a word in a Chromium page no
  longer drops a mark now and then, and a mention picked in Lark is no longer deleted
  when typing goes on.
- Core ngosen-1.14.6-1.

* Thu Nov 26 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.3-1
- In Chrome's rich text editors on GNOME, such as a forum reply box, a corrected word
  is no longer lost now and then when the editor comes back to focus only briefly. In
  WPS Office 12, adding a mark no longer keeps the old letters, and spreadsheet cells
  keep it.
- Core ngosen-1.14.3-1.

* Thu Nov 26 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.2-1
- In Chrome's rich text editors on GNOME, such as a forum reply box, a finished word
  keeps its tone mark after a Backspace, and fast typing no longer loses letters while
  the editor drops and retakes focus.
- Core ngosen-1.14.2-1.
* Wed Nov 25 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.1-1
- Emoji suggestions are off by default; turn them on per app with w in the ` menu;
  a slow Ctrl+Shift tap, held up to a second, still switches the mode; packages for
  Fedora 45.
- Core ngosen-1.14.1-1.

* Sun Nov 22 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.6.0-1
- In the underline mode, a selected word takes a new tone mark in GTK 4 apps and Chrome;
  no emoji suggestions for single letters, digits and chat shorthand; the convert key
  changes selected text on KDE, Sway and Hyprland; KDE Plasma shows the emoji row's
  numbers once; ngosen-check and ngosen-save-log commands; Spell Check is gone.
- Core ngosen-1.14.0-1.

* Sun Nov 22 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.5.1-1
- xterm types right with Backspace on Wayland and X11; learned xterm.js terminals are
  remembered across restarts; fields of apps without a name keep
  their per-field choices; the convert key points to the Convert page when an app gives no
  selected text; the edition is named Ngó Sen for IBus; core ngosen-1.13.2-1.

* Sat Nov 21 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.5.0-1
- Emoji while typing, with an Emoji page to edit, export and import keywords; convert
  selected text from TCVN3, VNI and other charsets in place; the switch key changes every
  app at once, and a new ngosen-toggle command switches from a desktop shortcut; teencode
  for chosen apps and drawn-out letters; core ngosen-1.13.1-1.

* Wed Nov 18 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.4.1-1
- Fast typing with Backspace right after Firefox opens on GNOME no longer loses a Backspace
  or mixes up letters; a tone retyped after a final consonant gives the right word; Brave
  on GNOME keeps its tones; the mode menu closes as in the fcitx5 edition; three settings
  labels drop "(experimental)"; core ngosen-1.12.2-1.

* Mon Nov 16 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.4.0-1
- Extra keys after a Vietnamese word no longer undo its marks; Space drops them, splits off
  a word or reads g as ng; Space keeps stretched words; core fixes for Firefox, web sheets
  and busy apps on GNOME; the Check tab reads the session's input method and the IBus
  engine list outside GNOME; words such as rose show as typed and the lock key swaps them;
  Backspace while a slow GNOME app reports keeps the marks; the IBus tray shows V or E and
  the menu's language item switches the app typed in last; core ngosen-1.11.2-1.

* Thu Nov 12 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.3.0-1
- Ctrl+Shift and OFF switch English and Vietnamese for the app in use only; Vim mode for each
  app; words starting with / stay as typed; Telex words with a forgotten circumflex or horn
  come out right; the mode menu can be set up; settings search and What's new; retype on
  Wayland; core ngosen-1.10.0-1.

* Wed Nov 11 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.2.3-1
- Words that start with a capital typed with Shift keep their marks in Sen; Enter after an
  underlined word retones it and expands its macro, as a space does; core ngosen-1.9.3-1.

* Tue Nov 10 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.2.2-1
- Sen types straight into every app, as the fcitx5 edition does, Electron apps, Chrome and
  terminals on X11 included; the mode menu picks the underline for one app. The option is now
  "Type with Sen". The icon and logo match the fcitx5 edition; the settings window shows whole
  values; core ngosen-1.9.0-1.

* Mon Nov 09 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.2.1-1
- On GNOME the engine removes the duplicate English (US) input source once and always types on
  the US layout.
- Sen types straight into the Chrome and Chromium address bar, as the fcitx5 edition does.
- Settings window: pages in a sidebar, About moves to the main menu, and the Check page reports
  what holds the input method and the forward-keys extension correctly; it also finds and
  removes what the fcitx5 installer left unchanged; backups record their edition; core
  ngosen-1.9.0-1.

* Mon Nov 09 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.2.0-1
- Sen is the default and remembers the mode picked for each app; Ctrl+Shift switches Vietnamese
  and English; retype, retone, macros in English, backup and restore, the keymap editor, the mode
  menu and a Check my machine page, as in fcitx5-ngosen; core ngosen-1.9.0-1.

* Sun Nov 08 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.1.4-1
- Typing with Sen on GNOME erases with BackSpace when the app's copy is stale, with an extension
  for GNOME 50.0-50.3; conflicts with fcitx5-ngosen; core ngosen-1.8.1-1.

* Sun Nov 01 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.1.3-1
- Typing with Sen runs on the core and types into X11 apps, tone keys typed together kept on GNOME,
  kitty on X11, marked on/off items in the menu, core ngosen-1.7.5-1.

* Fri Oct 30 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.1.2-1
- Stop resending unchanged menu items on focus changes, which stalled GNOME Shell on X11.

* Thu Oct 29 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.1.1-1
- Address bars type with the preedit when typing with Sen is on, Save typing log in the menu.

* Thu Oct 29 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.1.0-1
- New icon, Super+Space fix on GNOME 46, Backspace reopens the last word, core ngosen-1.7.0-1.

* Tue Oct 27 2026 Nguyen Phi <nguyenphidt@gmail.com> - 1.0.0-1
- First release.
