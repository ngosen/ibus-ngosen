{
  description = "Ngó Sen, a Vietnamese input method for IBus";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    # GitHub's archives leave the submodule out. misc/update-nix-core.sh keeps this at its commit.
    ngosen = {
      url = "github:ngosen/ngosen/a48007e8cb6e7207049a16a8b30517b9c886635c";
      flake = false;
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      ngosen,
    }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAllSystems (pkgs: rec {
        ibus-ngosen = pkgs.callPackage ./nix/package.nix {
          src = self;
          core = ngosen;
        };
        default = ibus-ngosen;
      });

      overlays.default = final: prev: {
        ibus-ngosen = final.callPackage ./nix/package.nix {
          src = self;
          core = ngosen;
        };
      };

      checks = forAllSystems (
        pkgs:
        let
          inherit (self.packages.${pkgs.stdenv.hostPlatform.system}) ibus-ngosen;
        in
        {
          typing = pkgs.callPackage ./nix/typing-test.nix { inherit ibus-ngosen; };
        }
      );

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
