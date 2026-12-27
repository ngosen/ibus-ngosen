# Releasing

What to update when a pull request is merged and when a version is released.

## After a pull request is merged

- `CHANGELOG.md`: one line under `## [Chưa phát hành]` saying what changed for the user, with the PR
  number. Part of every PR, not a follow-up.
- `README.md`: when a feature or the list of what this edition lacks changes.

## Branches

- `next` holds features, `patch` fixes for the current release, and `main` only what was released.
- After a release, bring `main` into `next` and `patch` through PRs.

## Releasing a version

The release is `X.Y.Z-N` (`N` is the packaging revision), tagged `ibus-ngosen-X.Y.Z-N`.

1. On a `release/X.Y.Z` branch, point the `ngosen` submodule at a released `ngosen-*` tag
   (`misc/check-core-tag.sh` must pass), run `misc/update-nix-core.sh` and set the version in `CMakeLists.txt`,
   `packaging/debian/changelog`, `packaging/rpm/ibus-ngosen.spec` and `packaging/rpm/opensuse/ibus-ngosen.spec`
   (each with a `%changelog` entry), `packaging/arch/PKGBUILD`, `packaging/aur/PKGBUILD`
   and `packaging/aur/bin/PKGBUILD`. `packaging/check-version.sh X.Y.Z-N` must
   pass; the release workflow runs it on the tag. For a feature release (a new X.Y), update `FEATURES` in
   `settings/ngosen_settings/whats_new.py` and the notice text in `src/ngosen-ibus-announce.cpp`, which
   updated users see once, with their Vietnamese in `po/vi.po`.
2. Run the full check in a real GNOME session from the release branch (see "Testing in a real GNOME
   session" in [AGENTS.md](AGENTS.md)) and list the results in the release PR.
3. `CHANGELOG.md`: turn `## [Chưa phát hành]` into `## [X.Y.Z-N] — DD/MM/YYYY` with a one-line summary,
   the core tag it uses and a link to the release, and start a new empty `## [Chưa phát hành]`.
4. Merge the PR into `main` once CI passes, then tag the merge commit through the API, not from a local
   checkout, where a stale local tag can point at the wrong commit:

   ```
   gh api repos/ngosen/ibus-ngosen/git/refs -f ref=refs/tags/ibus-ngosen-X.Y.Z-N -f sha=<merge commit>
   ```

5. Check the draft release before publishing: all packages and `SHA256SUMS` are attached and the sums
   match; release notes list only the systems typed on with this version.
6. Publish it: `gh release edit ibus-ngosen-X.Y.Z-N --repo ngosen/ibus-ngosen --draft=false --latest`.
   Arch packages are attached to the release like the others.
7. Publishing starts `Fedora COPR` (`copr.yml`), which builds the release tarball in the COPR project
   `nguyenphi/ngosen`, next to `fcitx5-ngosen`, and `AUR` (`aur.yml`), which pushes `packaging/aur/PKGBUILD`
   with the checksum of the release tarball to the AUR package `ibus-ngosen`,
   `packaging/aur/bin/PKGBUILD`, which installs the Arch package of the release, to `ibus-ngosen-bin`,
   and `packaging/aur/git/PKGBUILD`, which builds `next`, to `ibus-ngosen-git`, using the `AUR_SSH_KEY`
   secret; check that both pass. When `next` gains a dependency or moves an installed file, run
   `packaging/aur/publish.sh` from `next` instead of waiting for a release. It needs the `COPR_CONFIG` secret
   (the API token from https://copr.fedorainfracloud.org/api/) in the `release` environment. If it fails,
   rerun it: `gh workflow run copr.yml --repo ngosen/ibus-ngosen --ref ibus-ngosen-X.Y.Z-N`.
   The merge into `main` already started `Nix binary cache` (`nix-cache.yml`), which uploads the NixOS
   builds to `ngosen.cachix.org`; check that it passed too. If its push step is refused, renew the
   `CACHIX_AUTH_TOKEN` secret and rerun the failed jobs.
8. Refresh the APT, pacman and zypper repositories, which are built in `ngosen/ngosen` and run on their own
   only when a core version is released. Run the workflow from the newest `ngosen-*` tag and check that it
   passes:

   ```
   gh workflow run package-repos.yml --repo ngosen/ngosen --ref "$(gh release view --repo ngosen/ngosen --json tagName --jq .tagName)"
   ```
