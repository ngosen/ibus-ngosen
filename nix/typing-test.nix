# Types through a private ibus-daemon that runs the engine as users get it.
{
  runCommand,
  dbus,
  glibcLocales,
  gobject-introspection,
  ibus,
  ibus-ngosen,
  lib,
  libx11,
  libxtst,
  patchelf,
  python3,
  xvfb,
}:

let
  data = "${ibus-ngosen}/share/ibus-ngosen";
in
runCommand "ibus-ngosen-typing"
  {
    nativeBuildInputs = [
      dbus
      gobject-introspection
      ibus
      patchelf
      (python3.withPackages (ps: [ ps.pygobject3 ]))
      xvfb
    ];
    buildInputs = [ ibus ];
    # As ibus_daemon_typing_no_clicks in test/CMakeLists.txt, which leaves two tables out.
    env = {
      LC_ALL = "en_US.UTF-8";
      LOCALE_ARCHIVE = "${glibcLocales}/lib/locale/locale-archive";
      NGOSEN_IBUS_CHAT_SHORTHAND = "/no-chat-shorthand.tsv";
      NGOSEN_IBUS_DIACRITICS = "/no-diacritics.timsen";
      NGOSEN_IBUS_SIMPLE_COMPONENT = "${ibus}/share/ibus/component/simple.xml";
      NGOSEN_TEST_NO_X = "1";
      # The test itself loads these two by name.
      LD_LIBRARY_PATH = lib.makeLibraryPath [
        libx11
        libxtst
      ];
    };
  }
  ''
    # The engine only does less when one of these is missing, so typing alone would not show it.
    runpath=$(patchelf --print-rpath ${ibus-ngosen}/libexec/ibus-engine-ngosen)
    for library in libxcb.so.1 libxcb-xfixes.so.0 libxcb-xinput.so.0 libxcb-xtest.so.0 libwayland-client.so.0; do
      found=
      for dir in ''${runpath//:/ }; do
        [ ! -e "$dir/$library" ] || found=1
      done
      [ -n "$found" ] || { echo "$library is not on the engine's runpath"; exit 1; }
    done

    dbus-run-session --config-file=${dbus}/share/dbus-1/session.conf -- \
      sh ${../test/run-with-daemon.sh} python3 ${ibus-ngosen}/share/ibus/component \
      ${data}/vietnamese.cm.dict ${../test/ibus-daemon-typing.py}
    touch $out
  ''
