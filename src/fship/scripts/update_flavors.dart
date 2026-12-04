import 'dart:io';

void main(List<String> args) {
  if (args.isEmpty) {
    print('Please provide the new app name.');
    return;
  }

  final appName = args[0];

  final buildGradle = File('android/app/build.gradle');
  if (buildGradle.existsSync()) {
    String content = buildGradle.readAsStringSync();

    // Update dev, qa, uat
    content = content.replaceAll(
      RegExp(r'resValue "string", "app_name", ".* Dev"'),
      'resValue "string", "app_name", "$appName Dev"',
    );
    content = content.replaceAll(
      RegExp(r'resValue "string", "app_name", ".* QA"'),
      'resValue "string", "app_name", "$appName QA"',
    );
    content = content.replaceAll(
      RegExp(r'resValue "string", "app_name", ".* UAT"'),
      'resValue "string", "app_name", "$appName UAT"',
    );

    // Update prod: Find the resValue line inside the prod block and replace its string value
    content = content.replaceAllMapped(
      RegExp(r'(prod\s*\{[^}]*resValue "string", "app_name", ")[^"]+(")'),
      (match) => '${match.group(1)}$appName${match.group(2)}',
    );

    buildGradle.writeAsStringSync(content);
    print('✅ Updated android/app/build.gradle product flavors.');
  }

  final manifest = File('android/app/src/main/AndroidManifest.xml');
  if (manifest.existsSync()) {
    String content = manifest.readAsStringSync();
    // rename_app package overrides this with the hardcoded name, so we must restore it to use the flavor string
    content = content.replaceAll(
      RegExp(r'android:label="[^"]+"'),
      'android:label="@string/app_name"',
    );
    manifest.writeAsStringSync(content);
    print(
      '✅ Restored AndroidManifest.xml to use flavor-based @string/app_name.',
    );
  }
}
