#!/bin/bash

# Exit on error
set -e

echo "=========================================================="
echo "🔥 Firebase Binder for Super Template 🔥"
echo "=========================================================="
echo "This script will generate Firebase configurations for your"
echo "Sandbox (dev, qa, uat) and Live (prod) environments."
echo "Make sure you are logged into the Firebase CLI first!"
echo "Run: 'firebase login' if you haven't already."
echo "----------------------------------------------------------"

CONFIG_FILE=".firebase_config"

# Load saved configuration if it exists
if [ -f "$CONFIG_FILE" ]; then
  echo "Loading existing configuration from $CONFIG_FILE..."
  source "$CONFIG_FILE"
fi

# Prompt for Project IDs if empty
if [ -z "$SANDBOX_PROJECT" ]; then
  read -p "Enter your Sandbox Firebase Project ID (for dev, qa, uat): " SANDBOX_PROJECT
fi

if [ -z "$LIVE_PROJECT" ]; then
  read -p "Enter your Live Firebase Project ID (for prod): " LIVE_PROJECT
fi

# Prompt for bundle IDs if empty
if [ -z "$BUNDLE_ID" ]; then
  read -p "Enter your base App Bundle ID / Package Name (e.g. com.example.app): " BUNDLE_ID
fi

# Save the configuration for future runs
echo "SANDBOX_PROJECT=\"$SANDBOX_PROJECT\"" > "$CONFIG_FILE"
echo "LIVE_PROJECT=\"$LIVE_PROJECT\"" >> "$CONFIG_FILE"
echo "BUNDLE_ID=\"$BUNDLE_ID\"" >> "$CONFIG_FILE"

echo "Using Bundle ID: $BUNDLE_ID"
echo "Configuration saved to $CONFIG_FILE. To change these later, edit or delete $CONFIG_FILE."

echo ""
echo "=========================================================="
echo "⚙️  Configuring Sandbox Project ($SANDBOX_PROJECT)..."
echo "=========================================================="

echo "-> 1/3 Configuring DEV environment..."
flutterfire configure -y --project="$SANDBOX_PROJECT" \
  --out="lib/infrastructure/config/firebase_options_dev_temp.dart" \
  --platforms="android,ios,macos,web,windows" \
  --ios-bundle-id="${BUNDLE_ID}.dev" \
  --macos-bundle-id="${BUNDLE_ID}.dev" \
  --android-app-id="${BUNDLE_ID}.dev"

mkdir -p ios/firebaseConfig/dev
cp ios/Runner/GoogleService-Info.plist ios/firebaseConfig/dev/GoogleService-Info.plist

echo "-> 2/3 Configuring QA environment..."
flutterfire configure -y --project="$SANDBOX_PROJECT" \
  --out="lib/infrastructure/config/firebase_options_qa_temp.dart" \
  --platforms="android,ios,macos,web,windows" \
  --ios-bundle-id="${BUNDLE_ID}.qa" \
  --macos-bundle-id="${BUNDLE_ID}.qa" \
  --android-app-id="${BUNDLE_ID}.qa"

mkdir -p ios/firebaseConfig/qa
cp ios/Runner/GoogleService-Info.plist ios/firebaseConfig/qa/GoogleService-Info.plist

echo "-> 3/3 Configuring UAT environment..."
flutterfire configure -y --project="$SANDBOX_PROJECT" \
  --out="lib/infrastructure/config/firebase_options_uat_temp.dart" \
  --platforms="android,ios,macos,web,windows" \
  --ios-bundle-id="${BUNDLE_ID}.uat" \
  --macos-bundle-id="${BUNDLE_ID}.uat" \
  --android-app-id="${BUNDLE_ID}.uat"

mkdir -p ios/firebaseConfig/uat
cp ios/Runner/GoogleService-Info.plist ios/firebaseConfig/uat/GoogleService-Info.plist

echo ""
echo "=========================================================="
echo "⚙️  Configuring Live Project ($LIVE_PROJECT)..."
echo "=========================================================="
echo "-> 1/1 Configuring PROD environment..."
flutterfire configure -y --project="$LIVE_PROJECT" \
  --out="lib/infrastructure/config/firebase_options_prod_temp.dart" \
  --platforms="android,ios,macos,web,windows" \
  --ios-bundle-id="$BUNDLE_ID" \
  --macos-bundle-id="$BUNDLE_ID" \
  --android-app-id="$BUNDLE_ID"

mkdir -p ios/firebaseConfig/live
cp ios/Runner/GoogleService-Info.plist ios/firebaseConfig/live/GoogleService-Info.plist

echo ""
echo "=========================================================="
echo "✅ FlutterFire Configurations Generated!"
echo "=========================================================="
echo "⚡ Extracting keys directly into your .env files..."

# Ensure target .env files exist (touch them if they don't)
touch .env.dev .env.qa .env.uat .env.prod

# Run the Dart extractor script
dart run "${FSHIP_SCRIPTS:-scripts}/extract_firebase_env.dart" lib/infrastructure/config/firebase_options_dev_temp.dart .env.dev
dart run "${FSHIP_SCRIPTS:-scripts}/extract_firebase_env.dart" lib/infrastructure/config/firebase_options_qa_temp.dart .env.qa
dart run "${FSHIP_SCRIPTS:-scripts}/extract_firebase_env.dart" lib/infrastructure/config/firebase_options_uat_temp.dart .env.uat
dart run "${FSHIP_SCRIPTS:-scripts}/extract_firebase_env.dart" lib/infrastructure/config/firebase_options_prod_temp.dart .env.prod

# Clean up temp files
rm lib/infrastructure/config/firebase_options_dev_temp.dart
rm lib/infrastructure/config/firebase_options_qa_temp.dart
rm lib/infrastructure/config/firebase_options_uat_temp.dart
rm lib/infrastructure/config/firebase_options_prod_temp.dart

echo "=========================================================="
echo "🎉 All .env files successfully updated with Firebase keys!"
echo "Make sure you run: 'dart run build_runner build -d'"
echo "=========================================================="
