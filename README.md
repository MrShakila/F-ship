# fship — Flutter Ship

Memorable, easy CLI for orchestrating Flutter release workflows to Firebase App Distribution.

```bash
fship init                               # New Flutter project (GetX + clean arch + flavors), or set up flavors
fship ship qa                            # Interactive release: pick bump, confirm, build, distribute
fship ship qa --bump patch -y            # Auto-increment patch, no prompts
fship ship qa --resume-from distribute   # Retry after failure
fship create feature home                # Clean architecture feature (data, domain, presentation)
fship create widget price_tag on cart    # Widget with its own PriceTagController
fship flavor qa,uat,prod                 # Add flavors: entrypoints, Android productFlavors, config
fship sync                               # Firebase for every env, keys into .env files
fship fix                                # build_runner + dart fix
fship multi qa,uat --bump patch          # Release multiple flavors
fship pub --bump patch                   # Package publish: bump, changelog, commit & tag
fship status qa                          # Current version + last release info
fship check qa                           # Pre-flight checks before release
```

Short names, one per task. The original long names (`release`, `multi-release`, ...) still work. See [All Commands](#all-commands-and-options).


## Quick Start

**New project**

1. **Install**: `pip install fship`
2. **Create**: in an empty folder run `fship init` (asks for name, organization, flavors)
3. **Configure**: add `.env.<flavor>` files with `APPIDANDROID` and `APPIDIOS`
4. **Release**: `fship ship qa`

**Existing project**

1. **Install**: `pip install fship`
2. **Initialize**: `cd /path/to/flutter/project && fship init`
3. **Add Firebase App IDs**: follow the interactive setup guide
4. **Validate**: `fship validate`
5. **Pre-check**: `fship check qa`
6. **Release**: `fship ship qa` (or your flavor name)

## Why fship?

**Problem:** Manual Flutter releases to Firebase App Distribution are tedious and error-prone.
- Manual version bumping in pubspec.yaml
- Manual changelog creation
- Manual git tagging
- Manual APK/IPA building for each flavor
- Manual Firebase distribution
- Human error: wrong version, missing tags, incomplete changelogs

**Solution:** fship automates the entire workflow in one command, with safety features like auto-rollback and pre-release checks.

## Features

✓ **New Project Setup**
- `fship init` outside a Flutter project runs `flutter create`, adds GetX, scaffolds a clean architecture `home` feature, wires `main.dart` and a widget test, and sets up flavors
- Optional extra steps at the end: env classes, Firebase binding, splash icon, flavor app names

✓ **Clean Architecture Scaffolding**
- `fship create feature <name>` writes `lib/features/<name>/{data,domain,presentation}` (entity, model, repository, usecase, controller, binding, view)
- Single pieces too: `view` (with its own controller and binding), `controller`, `binding`, `usecase`, `repository`, `model`
- `widget`: a GetX widget with its own controller (`PriceTag` + `PriceTagController`), shared or inside a feature
- `form`: a `reactive_forms` form with enum keys and a GetX controller, from inline fields
- Never overwrites existing files unless `--force`

✓ **Flavor Setup**
- `fship flavor qa,uat,prod` creates `lib/main_<flavor>.dart`, Android `productFlavors` and `.config/fship.json`

✓ **Project Helpers (pure Python)**
- `env` Dart env classes from `.env.example`, `sync` Firebase for all envs, `keys` extract Firebase keys, `api` endpoint scaffold, `rename` and `title` app naming, `splash` Android 12 icon, `pull` API log from a device, `fix` code generation

✓ **GetX CLI Integration**
- `fship create page:home`, `fship generate locales ...`, `fship sort` run GetX CLI, installed on first use (`dart pub global activate get_cli`)

✓ **Interactive Setup Guide**
- Interactive `fship init` walks through Firebase App ID retrieval
- Links to Firebase Console
- Multiple environment variable setup options

✓ **Android & iOS Support**
- Build and distribute APK (Android), IPA (iOS), and AAB (Play Store)
- Separate Firebase app IDs: APPIDANDROID, APPIDIOS
- Flavor-specific build paths for both platforms
- Optional parallel APK + IPA builds (`FSHIP_PARALLEL_BUILDS=1`)

✓ **Version Management**
- Interactive release menu (build only, patch, minor, major, or exact version) with a plan and confirmation before anything runs
- Auto-increment: patch, minor, or major (non-prod flavors bump the app version too, e.g. `3.0.4-qa-2+79` → `3.0.5-qa-1+80`)
- Exact version specification
- Prod: pure semantic versioning (X.Y.Z+0, no suffix)
- Non-prod: flavor suffix (e.g., 3.0.4-qa-2+79)
- Format validation (X.Y.Z+B or X.Y.Z-suffix+B)

✓ **Changelog Generation**
- Auto-generate CHANGELOG.md from git history
- Uses git-chglog for professional formatting
- Release notes auto-generated from git log since last tag

✓ **Git Integration**
- Auto-commit version changes
- Auto-create git tags
- Track release history in git

✓ **Multi-Flavor Support**
- Separate configurations per flavor (qa, uat, prod, custom)
- Flavor-specific entrypoints, build paths, Firebase app IDs
- `fship multi qa,uat` releases multiple flavors in sequence

✓ **Auto-Rollback on Failure**
- If distribution fails after commit/tag, automatically reverts
- Restores original version in pubspec.yaml
- Deletes the git tag and resets the commit
- Resume cleanly with `--resume-from distribute`

✓ **Pre-Release Checks**
- `fship check <flavor>` validates everything before release
- Checks Flutter SDK, Firebase CLI, credentials, APK path

✓ **Release Status**
- `fship status [flavor]` shows current version, last release, pending commits

✓ **Real-Time Progress Output**
- Stream Flutter build output to console
- Stream Firebase CLI output to console
- Live progress visibility (no silent waiting)

✓ **Firebase Distribution**
- One-command distribution to Firebase App Distribution
- Customizable tester groups (testers, internal, external)
- Flavor-specific env files: `.env.qa`, `.env.uat`, `.env.prod`

✓ **Input Validation**
- Version format validation (X.Y.Z+B)
- Flavor existence checking
- Path traversal protection
- Firebase app ID format validation
- Required environment variable validation

✓ **Package Publish Mode**
- `fship pub` bumps version, generates changelog, commits, and tags — no build or Firebase steps
- Use before `dart pub publish` to prepare a package release
- Same `--bump` and `--version` options as `release`

✓ **Dry-Run Mode**
- Test version bumping, changelog, and tagging without building/distributing
- Perfect for validating setup

✓ **Resume From Failed Step**
- `--resume-from STEP` retries from failure point
- Skips already-completed steps

✓ **Environment Management**
- Auto-loads Firebase app IDs from `.env.{flavor}` or `.env.dev`
- Interactive setup if config missing
- No hardcoded secrets in repo
- Support for both Android and iOS app IDs

## How It Works (Full Flow)

1. **Bump version** in `pubspec.yaml` (interactive or auto)
2. **Generate CHANGELOG.md** via `git-chglog`
3. **Generate release_note.txt** from git log since last tag
4. **Git commit** version changes
5. **Git tag** the release
6. **Build APK/IPA** for the flavor (with real-time progress)
7. **Distribute to Firebase App Distribution** (with real-time progress)

## Installation

**Via PyPI (Recommended)**
```bash
pip install fship
```

**From Source (Development)**
```bash
git clone https://github.com/MrShakila/F-ship.git
cd F-ship
pip install -e .
```

## Setup (One Time)

```bash
cd /path/to/your/flutter/project

# Interactive setup with Firebase App ID guide
fship init

# Validate setup
fship validate
```

### New Project

Run `fship init` in a folder that is not a Flutter project:

```bash
fship init                                            # prompts for name, organization, flavors
fship init --name my_app --org com.acme --flavors qa,uat,prod
```

It runs `flutter create`, adds `get`, generates the clean architecture `home` feature, wires `lib/main.dart` and `test/widget_test.dart`, then adds the flavors (entrypoints, Android `productFlavors`, `.config/fship.json`). iOS schemes and build configurations are not automated, add them in Xcode.

### Interactive Init Guide

In an existing Flutter project, `fship init` will walk you through:

1. **Configure Flavors** — Choose which flavors (qa, uat, prod, custom)
2. **Get Firebase App IDs** — Interactive guide with Firebase Console links
3. **Set Environment Variables** — Choose between .env files or exports
4. **Optional extra setup** — env classes (`fship env`), Firebase binding (`fship sync`), splash icon (`fship splash`), flavor app names (`fship title`). Each defaults to no.

### Configuration File Structure

After running `fship init`, your config is stored in `.config/fship.json`:

```json
{
  "flavors": {
    "qa": {
      "firebase_app_id_env_android": "APPIDANDROID",
      "firebase_app_id_env_ios": "APPIDIOS",
      "entrypoint": "lib/main_qa.dart",
      "apk_path": "build/app/outputs/flutter-apk/app-qa-release.apk",
      "ipa_path": "build/ios/ipa/fship-qa-release.ipa",
      "groups": "testers"
    }
  }
}
```

## Usage

### Interactive Release

```bash
fship ship qa
# Current version: 1.2.3+45
#   1) build only: 1.2.3-qa-1+46
#   2) patch: 1.2.4-qa-1+46
#   3) minor: 1.3.0-qa-1+46
#   4) major: 2.0.0-qa-1+46
# Select 1-4 or enter version (1):
# Plan: qa  1.2.3+45 → 1.2.4-qa-1+46  build=yes  distribute=yes  push=yes
# Proceed? [y/n] (y):
```

Run `fship ship` with no flavor to pick one from a list. Use `-y` to skip the confirmation. The prompts are skipped automatically when stdin is not a terminal (CI).

### Exact Version (Non-Interactive)

```bash
fship ship qa --version 1.2.4+46
```

### Auto-Increment

```bash
fship ship prod --bump patch  # 1.2.3+45 → 1.2.4+0
fship ship qa --bump patch    # 1.2.3+45 → 1.2.4-qa-1+46 (non-prod keeps a flavor suffix)
fship ship qa --bump minor    # 1.2.3+45 → 1.3.0-qa-1+46
```

### Dry Run (Skip Build & Distribution)

```bash
fship ship qa --skip-build --skip-distribute
# Only bumps version, generates changelog, commits, tags
```

### Retry Failed Release

If release fails at any step, fix the issue and resume from that point:

```bash
fship ship qa --resume-from build       # Retry build and distribution
fship ship qa --resume-from distribute  # Retry distribution only
```

Steps: `version`, `changelog`, `notes`, `tag`, `build`, `distribute`

If release fails after git commit/tag, fship **auto-rolls back** the version bump and deletes the tag so you can retry cleanly.

### Pre-Release Checks

```bash
fship check qa
# ✓ Config: flavor 'qa' found
# ✓ Flutter: Flutter 3.x.x
# ✓ Firebase CLI: 13.x.x
# ✓ APPIDANDROID: set
# ⚠ APPIDIOS not set (iOS distribution will be skipped)
```

### Release Status

```bash
fship status qa
# Current version: 3.0.4-qa-2+79
# Last release: v3.0.4-qa-2+79
# Released: 2 days ago
# Pending commits: 3
```

### Multi-Flavor Release

```bash
fship multi qa,uat --bump patch
# Releases qa first, then uat
# Shows per-flavor success/failure summary
```

### Clean Architecture Scaffolding

```bash
fship create feature user_profile    # all layers, 8 files
fship create view cart               # view + its own CartController + binding (no usecase needed)
fship create controller cart
fship create usecase cart --force    # overwrite existing files
```

Output goes to `lib/features/<name>/`:

```
data/models, data/repositories              model, repository implementation
domain/entities, repositories, usecases     entity, repository interface, usecase
presentation/controllers, bindings, views   GetxController, Bindings, GetView
```

Names must be snake_case. Existing files are skipped unless you pass `--force`.

**Routes:** after `feature`, `view` or `binding`, once both the view and the binding exist, fship adds a `GetPage` for `/<name>` and the two imports to your GetPage list. It looks for `app_pages.dart` first, then `main.dart`, then any file with a `GetPage` list. If it finds none, it prints the snippet to paste. If your project keeps route names in GetX CLI's `abstract class Routes` / `_Paths` (the `app_routes.dart` file), fship adds `static const NAME = ...` to both and uses `name: _Paths.NAME` (path `/user-profile` for `user_profile`). Otherwise it writes `name: '/<name>'`. A route that already exists is left alone. Pass `--no-route` to skip it. Forms with a colon (`page:home`, `screen:home`) go to GetX CLI.

#### Widgets

```bash
fship create widget price_tag            # shared: lib/core/widgets/price_tag/
fship create widget price_tag on cart    # lib/features/cart/presentation/widgets/price_tag/
```

Each widget gets a folder with two files:

```
price_tag.dart              PriceTag, a StatelessWidget wrapping GetBuilder<PriceTagController>
price_tag_controller.dart   PriceTagController extends GetxController
```

The widget creates its own controller through `GetBuilder(init: ...)`, so there is no binding to register, and the controller is removed with the widget. It takes an optional `tag`, so one screen can show several instances with a separate controller each.

### Forms

```bash
fship create form login email:email password:password remember:bool
fship create form profile first_name last_name age:int on account
```

Fields are `name` or `name:type` (snake_case). Types: `string` (default), `email`, `password`, `int`, `double`, `bool`. Output goes to `lib/core/forms/<name>/`, or `lib/features/<feature>/presentation/forms/<name>/` with `on <feature>`:

- `<name>_form_controller.dart`: a `<Name>FormKey` enum, a `FormGroup` keyed by `<Name>FormKey.<field>.name`, `submit()`, and disposal
- `<name>_form.dart`: `ReactiveForm` with one field per entry and a submit button

Adds `reactive_forms` with `flutter pub add` when it is missing from `pubspec.yaml`.

### Flavors

```bash
fship flavor qa,uat,prod
```

Creates `lib/main_<flavor>.dart`, adds `productFlavors` to `android/app/build.gradle(.kts)` (`.qa`, `.uat` application ID suffixes, none for `prod`) and writes `.config/fship.json`. Existing files are skipped. iOS schemes are manual.

### Project Helpers

```bash
fship env                          # Dart env classes from .env.example
fship sync                         # flutterfire configure for dev/qa/uat/prod, keys into .env.* files
fship keys options.dart .env.dev   # extract Firebase keys into one or more .env files
fship api                          # scaffold an API endpoint (model, provider, client, interface)
fship rename                       # app name, bundle ID, Dart package name
fship title "My App"               # Android flavor app names
fship splash                       # assets/images/app_icon_splash.png (needs Pillow)
fship pull dev android --clear     # pull api_log.txt into logs/ and split it per API
```

`sync` needs `firebase login` and `flutterfire_cli`. `splash` needs Pillow: `pipx inject fship Pillow` or `pip install fship[images]`. `pull` uses the app ID base `com.brownsgroup.leads`, override it with `FSHIP_APP_ID_BASE`. `env` and `api` expect the `lib/infrastructure/...` layout of the Flutter GetX template. `title` only edits a Groovy `build.gradle`.

### Code Generation and GetX CLI

```bash
fship fix                          # build_runner build --delete-conflicting-outputs, then dart fix --apply
fship fix --watch                  # build_runner watch mode only
fship generate locales assets/locales
fship sort lib                     # sort imports and format (GetX CLI)
```

GetX CLI (`get_cli`) is installed automatically on first use.

### Android App Bundle (Play Store)

Build AAB directly using Flutter's appbundle target. The `build_aab` function in `operations/builder.py` handles this — wire it into a custom step or extend the release flow.

### Package Publish (pub.dev)

For Dart/Flutter packages — bumps version, generates changelog, commits, and tags. No build or Firebase distribution.

```bash
fship pub --bump patch         # 0.9.5 → 0.9.6, commit, tag v0.9.6
fship pub --version 1.0.0+0   # Exact version
fship pub --no-push            # Commit + tag locally, push manually
```

Then publish the package:

```bash
dart pub publish
```

### Parallel iOS + Android Builds

Set environment variable to enable parallel builds:

```bash
FSHIP_PARALLEL_BUILDS=1 fship ship qa
# Builds APK and IPA simultaneously using threads
```

## Environment Setup

### Option 1: Single .env.dev file (for development)

Create `.env.dev` with both Android and iOS app IDs:

```bash
# .env.dev (add to .gitignore)
APPIDANDROID=1:123456:android:abcdef...
APPIDIOS=1:987654:ios:fedcba...
```

### Option 2: Flavor-Specific Files (Recommended for CI/CD)

Flavor determined by filename:

```bash
# .env.qa
APPIDANDROID=1:111111:android:aaaaaa...
APPIDIOS=1:222222:ios:bbbbbb...

# .env.uat
APPIDANDROID=1:333333:android:cccccc...
APPIDIOS=1:444444:ios:dddddd...

# .env.prod
APPIDANDROID=1:555555:android:eeeeee...
APPIDIOS=1:666666:ios:ffffff...
```

### Option 3: Export as Environment Variables

```bash
export APPIDANDROID='1:123456:android:abcdef...'
export APPIDIOS='1:987654:ios:fedcba...'
fship ship qa
```

### Getting Firebase App IDs

1. Go to [Firebase Console](https://console.firebase.google.com)
2. Select your project
3. Click **Project Settings** (gear icon)
4. Select **Your apps** tab
5. Find your app and click it
6. Copy the **Google App ID** (format: `1:123456789:android:abcdef...` or `1:123456789:ios:ghijkl...`)

## All Commands and Options

### Commands

**Names:** each task has one short name. The original long names (`release`, `multi-release`, `publish`, `pre-check`, `flavors`, `firebase`, `firebase-env`, `envs`, `api-log`, `app-name`, `gen`) still work.

| Command | Description |
|---|---|
| `fship ship <flavor>` | Full release: version bump → changelog → tag → build → distribute |
| `fship pub` | Package publish: version bump → changelog → commit → tag (no build/distribute) |
| `fship create <kind> <name>` | Clean architecture scaffold in `lib/features/<name>/` (data, domain, presentation). Kinds: `feature` (all), `view` (view, controller, binding), `controller`, `binding`, `usecase`, `repository`, `model`, `widget` (own `<Name>Controller`, `widget <name> [on <feature>]`), `form` (`form <name> <field[:type]>... [on <feature>]`). `--force` overwrites, `--no-route` skips route registration. Other forms like `page:home` go to GetX CLI |
| `fship generate <what>` | GetX CLI generators, e.g. `fship generate locales assets/locales` |
| `fship sort` | Sort imports and format Dart files (GetX CLI) |
| `fship api` | Scaffold an API endpoint: model, provider, client, interface, cancel token (interactive) |
| `fship env` | Generate Dart env classes (dev, qa, uat, prod) from `.env.example` |
| `fship sync` | `flutterfire configure` for sandbox and live, then write keys to `.env.*` files |
| `fship keys <options.dart> <.env...>` | Extract Firebase keys from a generated options file into `.env` files |
| `fship fix` | `build_runner build` then `dart fix --apply` (`--watch` runs build_runner in watch mode) |
| `fship rename` | Change app display name, bundle ID and Dart package name (interactive) |
| `fship title "<name>"` | Update Android flavor app names in `build.gradle` and the manifest label |
| `fship splash` | Build `assets/images/app_icon_splash.png` from `app_icon.png` (needs Pillow: `pipx inject fship Pillow`) |
| `fship pull [flavor] [android\|ios] [--clear]` | Pull `api_log.txt` from a device or simulator into `logs/` |
| `fship multi <flavors>` | Release multiple flavors in sequence (e.g., `qa,uat`) |
| `fship status [flavor]` | Show current version, last release tag, and pending commit count |
| `fship check <flavor>` | Pre-flight checks: Flutter SDK, Firebase CLI, credentials, APK path |
| `fship init` | In a Flutter project: configure flavors and Firebase app IDs. Elsewhere: create a new project with GetX, a clean architecture `home` feature and flavors (`--name`, `--org`, `--flavors`). Ends with optional extra setup prompts: `env`, `sync`, `splash`, `title` (skipped when not interactive) |
| `fship flavor <list>` | Add flavors to the current project: `lib/main_<flavor>.dart`, Android `productFlavors`, `.config/fship.json`. iOS schemes are manual |
| `fship validate` | Check tools (flutter, firebase, git), config schema, and env vars |
| `fship help` | Full help with all commands, options, and examples |
| `fship version` | Show installed fship version |
| `fship upgrade` | Upgrade fship with the tool that installed it (`pipx upgrade fship`, or `pip install --upgrade fship`) |

### Release Options

| Option | Description |
|---|---|
| `<flavor>` | Flavor to release: `qa`, `uat`, `prod`, or custom. Prompted if omitted |
| `--version, -v VERSION` | Exact version (e.g., `3.0.4+79`). Skips interactive prompt |
| `--bump, -b PART` | Auto-increment: `patch`, `minor`, or `major`. Prod resets build to 0, other flavors keep a flavor suffix and a rising build number |
| `--skip-build` | Skip Flutter build step (useful for testing config) |
| `--skip-distribute` | Skip Firebase distribution (dry-run mode) |
| `--no-push` | Commit and tag locally — don't push to remote |
| `--yes, -y` | Skip the confirmation prompt |
| `--resume-from STEP` | Retry from a specific step after failure (see steps below) |

**Resume steps** (in order): `version` → `changelog` → `notes` → `tag` → `build` → `distribute`

### Multi-Release Options

| Option | Description |
|---|---|
| `<flavors>` | Required. Comma-separated flavor list (e.g., `qa,uat,prod`) |
| `--bump, -b PART` | Auto-bump all flavors: `patch`, `minor`, or `major` |
| `--skip-build` | Skip build for all flavors |
| `--skip-distribute` | Skip distribution for all flavors |
| `--no-push` | Local only for all flavors |

### Publish Options

| Option | Description |
|---|---|
| `--version, -v VERSION` | Exact version (e.g., `1.2.3+0`). Interactive if omitted |
| `--bump, -b PART` | Auto-increment: `patch`, `minor`, or `major` |
| `--no-push` | Commit and tag locally — don't push to remote |

### Environment Variables

| Variable | Description |
|---|---|
| `APPIDANDROID` | Firebase Android App ID (in `.env.{flavor}`) |
| `APPIDIOS` | Firebase iOS App ID (in `.env.{flavor}`) |
| `FSHIP_PARALLEL_BUILDS=1` | Build APK and IPA simultaneously using threads |

### Release Examples

```bash
# Interactive (prompts for version)
fship ship qa

# Exact version
fship ship qa --version 3.0.4+79

# Auto-increment (patch)
fship ship qa --bump patch     # X.Y.Z+B → X.Y.(Z+1)-qa-1+(B+1)

# Auto-increment (minor)
fship ship qa --bump minor     # X.Y.Z+B → X.(Y+1).0-qa-1+(B+1)

# Auto-increment (major)
fship ship qa --bump major     # X.Y.Z+B → (X+1).0.0-qa-1+(B+1)

# Prod flavor (semantic versioning, no suffix)
fship ship prod --bump patch   # X.Y.Z+B → X.Y.(Z+1)+0

# Dry run (version + changelog + tag, no build/distribute)
fship ship qa --skip-build --skip-distribute

# No push (local commit/tag only)
fship ship qa --no-push

# Retry from build (after fixing app ID, build paths, etc.)
fship ship qa --resume-from build

# Retry from distribution (after fixing Firebase config)
fship ship qa --resume-from distribute

# Custom flavor (user-defined in .config/fship.json)
fship ship staging --version 2.0.0+0
```

### Version Format

**Standard flavors (qa, uat, custom)**:
- With suffix: `X.Y.Z-suffix+B` (e.g., `3.0.4-qa-2+79`)
- Without suffix: `X.Y.Z+B` (e.g., `3.0.4+77`)
- Build only adds the flavor suffix: `3.0.4+77` → `3.0.4-qa-1+78`
- `--bump patch|minor|major` bumps the app version and restarts the suffix: `3.0.4-qa-2+79` → `3.0.5-qa-1+80`

**Prod flavor**:
- Pure semantic: `X.Y.Z+0` (e.g., `3.0.5+0`)
- No suffix names (just numbers)
- Bumping uses standard semantic versioning

### Resume Steps

When using `--resume-from STEP`, available steps are:

1. `version` — Update pubspec.yaml
2. `changelog` — Generate CHANGELOG.md
3. `notes` — Generate release notes
4. `tag` — Commit and create git tag
5. `build` — Build APK/IPA
6. `distribute` — Distribute to Firebase App Distribution

### Resume From Failed Step

If release fails at any step, fix the issue and retry from that point:

```bash
# Release failed at build step
fship ship qa --resume-from build       # Skip version/changelog/tag, retry build

# Release failed at distribution
fship ship qa --resume-from distribute  # Skip build, retry distribution

# Available steps: version, changelog, notes, tag, build, distribute
```

**Example workflow**:
```bash
fship ship qa --version 3.0.5+0
# → Firebase distribution fails (wrong app ID)

# Fix: Update .env.qa with correct APPIDANDROID

fship ship qa --resume-from distribute
# → Retries distribution (skips version bump, build, tag)
```

## Prerequisites

- Python 3.11+
- Flutter SDK
- Firebase CLI: `npm install -g firebase-tools`
- git-chglog: `brew install git-chglog` (macOS) or `npm install -g git-chglog`
- Optional: `flutterfire_cli` for `fship sync`, Pillow for `fship splash`; GetX CLI is installed on first use

## Troubleshooting

**"Firebase app ID not set"**
```bash
fship init           # Run setup again
fship validate       # Check configuration
```

**"Firebase CLI not found"**
```bash
npm install -g firebase-tools
firebase login
```

**"git-chglog not found"**
```bash
brew install git-chglog
# or
npm install -g git-chglog
```

**"Commits/tags not created, but version was bumped"**
- Ensure you're in a git repo
- Check `git status` for uncommitted changes
- Verify git is configured with name and email

**Release failed, want to retry from a specific step?**
- Fix the underlying issue (e.g., update app IDs, check Firebase setup)
- Use `--resume-from` to skip completed steps and retry from failure point:
```bash
fship ship qa --resume-from build       # Retry build (skip version/tag)
fship ship qa --resume-from distribute  # Retry distribution (skip build)
```

## Security

fship has built-in protections:
- ✓ Version format validation
- ✓ Path traversal protection
- ✓ Firebase app ID format validation
- ✓ Flavor existence checking
- ✓ No shell injection vulnerabilities
- ✓ Environment variable validation

See [SECURITY_AUDIT.md](SECURITY_AUDIT.md) for details.

## Development

```bash
git clone https://github.com/MrShakila/F-ship.git
cd F-ship
pip install -e .
fship --help
```

### Running Tests

```bash
pytest tests/ -v
```

## License

MIT — See [LICENSE](LICENSE)

## Contributing

Issues and PRs welcome. See [GitHub](https://github.com/MrShakila/F-ship)
