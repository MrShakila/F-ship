# Scripts

This folder contains utility scripts and tools to help automate various tasks in the development and deployment lifecycle of the Flutter GetX Template project.

## Available Scripts

### `create_api.dart`
**Purpose**: An interactive CLI tool that automatically scaffolds boilerplate for new API endpoints, including Models, Provider implementations, API Client mappings, Interface methods, and Cancel Tokens.

**Usage**:
```bash
dart run scripts/create_api.dart
```

### `generate_envs.dart`
**Purpose**: Automatically scaffolds and synchronizes all Dart environment classes (`env.dev.dart`, `env.prod.dart`, `env.qa.dart`, `env.uat.dart`, and the master `env.dart`) based on the keys defined in your `.env.example` file. 

**Usage**:
Whenever you add or rename a key in your `.env` configuration, run this script to generate the boilerplate code, followed by the code generator:
```bash
dart run scripts/generate_envs.dart
dart run build_runner build --delete-conflicting-outputs
```

### `bind_firebase.sh`
**Purpose**: Generates Firebase configurations for your Sandbox (dev, qa, uat) and Live (prod) environments.

**Usage**:
```bash
bash scripts/bind_firebase.sh
```

### `extract_firebase_env.dart`
**Purpose**: Extracts Firebase environment variables from a generated Dart file and writes them to the target environment files.

**Usage**:
```bash
dart run scripts/extract_firebase_env.dart <source_dart_file> <target_env_file1> [<target_env_file2> ...]
```

### `generate.sh`
**Purpose**: A unified script that handles generating boilerplate code (e.g., Freezed, Envied) and App Localizations (`flutter gen-l10n`).

**Usage**:
```bash
bash scripts/generate.sh
```

### `rename_project.sh`
**Purpose**: Allows you to easily change the Display Name of your app and the underlying Package ID (Bundle ID) across all supported platforms simultaneously.

**Usage**:
```bash
bash scripts/rename_project.sh
```

### `update_flavors.dart`
**Purpose**: Automatically configures the iOS schema files in Xcode and Android build configurations based on flavor parameters.

**Usage**:
```bash
dart run scripts/update_flavors.dart
```
