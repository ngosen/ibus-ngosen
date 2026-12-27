{
  lib,
  stdenv,
  src,
  core,
  adwaita-icon-theme,
  cargo,
  cmake,
  gettext,
  gobject-introspection,
  gtk4,
  ibus,
  libadwaita,
  libxcb,
  ninja,
  pkg-config,
  python3,
  rustc,
  wayland,
  wrapGAppsHook4,
}:

let
  pythonEnv = python3.withPackages (ps: [ ps.pygobject3 ]);

  cmakeLists = builtins.readFile ../CMakeLists.txt;
  version = builtins.head (
    builtins.match ".*project\\(ibus-ngosen VERSION ([0-9.]+) .*" (
      builtins.replaceStrings [ "\n" ] [ " " ] cmakeLists
    )
  );
in
stdenv.mkDerivation {
  pname = "ibus-ngosen";
  inherit version src;

  nativeBuildInputs = [
    cargo
    cmake
    gettext
    gobject-introspection
    ninja
    pkg-config
    pythonEnv
    rustc
    wrapGAppsHook4
  ];

  buildInputs = [
    gtk4
    ibus
    libadwaita
    pythonEnv
  ];

  strictDeps = true;
  # Only the Python programs need it: wrapping the engine would change its process name.
  dontWrapGApps = true;

  # NixOS users build this package themselves on every update, so the tests stay out of it.
  cmakeFlags = [ (lib.cmakeBool "NGOSEN_IBUS_TESTS" false) ];

  postPatch = ''
    rm -rf ngosen
    cp -r --no-preserve=mode ${core} ngosen
  '';

  preConfigure = ''
    export CARGO_HOME=$TMPDIR/cargo
  '';

  # The engine loads these with dlopen, so they have to be on its runpath; patchelf --shrink-rpath
  # would drop them as unused if they were added before fixup.
  postFixup = ''
    patchelf --add-rpath ${
      lib.makeLibraryPath [
        libxcb
        wayland
      ]
    } $out/libexec/ibus-engine-ngosen
    for script in $out/libexec/ibus-setup-ngosen $out/bin/ibus-ngosen-{check,save-log,toggle}; do
      wrapGApp $script --prefix XDG_DATA_DIRS : ${adwaita-icon-theme}/share
    done
  '';

  meta = {
    description = "Ngó Sen, a Vietnamese input method for IBus";
    homepage = "https://github.com/ngosen/ibus-ngosen";
    license = with lib.licenses; [
      gpl3Plus
      lgpl21Plus
      cc-by-sa-40
      # nixpkgs has no entry for ODC-By-1.0.
      {
        spdxId = "ODC-By-1.0";
        fullName = "Open Data Commons Attribution License v1.0";
        free = true;
      }
    ];
    platforms = lib.platforms.linux;
    # NixOS accepts only packages with this in i18n.inputMethod.ibus.engines.
    isIbusEngine = true;
  };
}
