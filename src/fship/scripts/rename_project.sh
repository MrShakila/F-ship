#!/bin/bash

# Exit on error
set -e

echo "=========================================================="
echo "🚀 App Renamer & Package ID Changer 🚀"
echo "=========================================================="
echo "This script will change the Display Name of your app and"
echo "the underlying Package ID (Bundle ID) across all platforms."
echo "----------------------------------------------------------"

read -p "Enter your new App Display Name (e.g. My Awesome App): " APP_NAME
read -p "Enter your new Package ID / Bundle ID (e.g. com.company.app): " PACKAGE_ID
read -p "Enter your new internal Dart Package Name (snake_case, e.g. lead_management_app): " DART_PACKAGE_NAME

echo ""

if [ -n "$DART_PACKAGE_NAME" ]; then
  CURRENT_PACKAGE_NAME=$(grep "^name: " pubspec.yaml | awk '{print $2}')
  echo "⚙️  Changing internal Dart Package Name from '$CURRENT_PACKAGE_NAME' to '$DART_PACKAGE_NAME' ..."
  
  # Update pubspec.yaml
  sed -i '' "s/^name: $CURRENT_PACKAGE_NAME/name: $DART_PACKAGE_NAME/" pubspec.yaml
  
  # Update imports in dart files
  if [ -d "lib" ]; then
    find lib -type f -name "*.dart" -exec sed -i '' "s/package:$CURRENT_PACKAGE_NAME\//package:$DART_PACKAGE_NAME\//g" {} +
  fi
  if [ -d "test" ]; then
    find test -type f -name "*.dart" -exec sed -i '' "s/package:$CURRENT_PACKAGE_NAME\//package:$DART_PACKAGE_NAME\//g" {} +
  fi
  if [ -d "scripts" ]; then
    find scripts -type f -name "*.dart" -exec sed -i '' "s/package:$CURRENT_PACKAGE_NAME\//package:$DART_PACKAGE_NAME\//g" {} +
  fi
fi

if [ -n "$APP_NAME" ]; then
  echo "⚙️  Changing App Display Name to: $APP_NAME ..."
  flutter pub run rename_app:main all="$APP_NAME"
  
  echo "⚙️  Updating Android Flavor App Names..."
  dart run "${FSHIP_SCRIPTS:-scripts}/update_flavors.dart" "$APP_NAME"
fi

if [ -n "$PACKAGE_ID" ]; then
  echo "⚙️  Changing Package ID to: $PACKAGE_ID ..."
  flutter pub run change_app_package_name:main "$PACKAGE_ID"
fi

echo "=========================================================="
echo "✅ App successfully renamed!"
echo "If you changed the Package ID, you should run:"
echo "  fship firebase"
echo "To reconfigure Firebase and your .env files with your new App ID."
echo "=========================================================="
