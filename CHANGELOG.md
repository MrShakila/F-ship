# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.14.1] - 2026-12-22

### Fixed

- `pre-check --ios`: read build settings with `-project` and timeouts so it no longer hangs on Pods or package resolution

## [0.14.0] - 2026-12-22

### Added

- `fship release --dry-run`: show the version and steps without changing anything
- `fship pre-check <flavor> --ios`: check scheme, bundle ID, team, signing identity and GoogleService-Info.plist before a slow archive

## [0.13.0] - 2026-12-22

### Added

- `fship release` asks for the platform (android, ios or both) when interactive; `--platform` / `-p` skips the prompt

## [0.12.2] - 2026-12-15

### Fixed

- IPA distribution: upload the IPA found by the build step instead of the configured `ipa_path`

## [0.12.1] - 2026-12-15

### Fixed

- IPA detection: find built IPA by globbing `build/ios/ipa` when the filename differs

## [0.12.0] - 2026-12-08

### Added

- `fship upgrade`: update fship using pipx or pip

## [0.11.1] - 2026-12-08

### Fixed

- Flavor env files no longer leak into each other: a key missing from `.env.<flavor>` is reported instead of reusing another flavor's Firebase app ID, and the interactive flavor prompt no longer loads every `.env.*` file

### Changed

- `fship check` shows the Firebase project number and app id suffix instead of just "set"

## [0.11.0] - 2026-12-08

### Added

- `fship create feature|view|binding` registers the GetPage route automatically (`--no-route` to skip), using the `Routes` / `_Paths` constants when the project has them
- `fship create view <name>` also writes its own controller and binding
- `fship create widget <name> [on <feature>]`: widget with its own GetX controller
- `fship create form <name> <field[:type]>... [on <feature>]`: `reactive_forms` form with enum keys and a GetX controller

### Changed

- Clean architecture scaffolding command is `fship create` (was `make`)

### Fixed

- Route registration no longer crashes when a directory is named `*.dart`

## [0.10.0] - 2026-12-07

### Added

- `fship init` outside a Flutter project creates a new project (GetX, clean architecture `home` feature, flavors) and offers optional extra setup
- `fship create <kind> <name>`: clean architecture scaffolding in `lib/features/<name>`
- `fship flavor`: entrypoints, Android `productFlavors` and `.config/fship.json`
- Project helper commands ported to Python: `env`, `sync`, `keys`, `api`, `rename`, `title`, `splash`, `pull`, `fix`
- GetX CLI passthrough: `generate`, `sort`, `create page:x`, installed on first use
- Interactive release: flavor prompt, release kind menu, plan confirmation, `--yes`
- Short command names: `ship`, `multi`, `pub`, `check`, `flavor`, `sync`, `keys`, `env`, `pull`, `title`, `fix` (long names still work)

### Changed

- Non-prod `--bump patch|minor|major` now bumps the app version (`3.0.4-qa-2+79` becomes `3.0.5-qa-1+80`)

## [0.9.5] - 2026-05-08

### Fixed

- Build number collisions across flavors: scan git tags before bumping so concurrent qa+uat releases from the same base never produce the same `+N` build number

## [0.2.0] - 2026-05-08

### Added

- `fship init` command for quick default config setup
- Enhanced package metadata (classifiers, keywords)
- MIT License file

### Changed

- Simplified config initialization (template-based vs interactive)

## [0.1.1] - 2026-05-08

### Fixed

- PyPI package metadata (author, license, URLs)
- Interactive .env.dev setup for Firebase app IDs

## [0.1.0] - 2026-05-08

### Added

- Initial release of fship
- CLI for orchestrating Flutter release workflows to Firebase App Distribution
- Interactive version bumping (interactive, auto-increment, or exact version)
- CHANGELOG generation via git-chglog
- Release notes generation from git log
- Git tagging and commit management
- APK building for Flutter flavors
- Firebase App Distribution integration
- `fship init` command for project setup
- `fship validate` command for configuration validation
- `fship release` command with flavor support (e.g., `fship release qa`)
- PyPI publish workflow
