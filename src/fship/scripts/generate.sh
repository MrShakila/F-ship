#!/bin/bash

# Exit on error
set -e

echo "=========================================================="
echo "🚀 Generating Code & Localizations 🚀"
echo "=========================================================="

echo "🌐 1. Generating App Localizations (flutter gen-l10n)..."
# flutter gen-l10n

echo ""
echo "⚙️  2. Running Build Runner (Freezed, JSON Serializable, Envied)..."
dart run build_runner build --delete-conflicting-outputs   

echo ""
echo "🛠️  3. Applying Dart Fixes..."
dart fix --apply

echo ""
echo "=========================================================="
echo "✅ Code generation perfectly complete!"
echo "=========================================================="
