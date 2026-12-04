import 'dart:io';

void main(List<String> args) {
  if (args.isEmpty) {
    print(
      'Usage: dart extract_firebase_env.dart <source_dart_file> <target_env_file1> [<target_env_file2> ...]',
    );
    exit(1);
  }

  final sourceFile = File(args[0]);
  if (!sourceFile.existsSync()) {
    print('Error: source file ${sourceFile.path} does not exist.');
    exit(1);
  }

  final content = sourceFile.readAsStringSync();
  final envUpdates = <String, String>{};

  final platforms = ['web', 'android', 'ios', 'macos', 'windows'];

  for (final platform in platforms) {
    // Regex to find the FirebaseOptions block for each platform
    final blockRegex = RegExp(
      'static (const )?FirebaseOptions $platform = FirebaseOptions\\((.*?)\\);',
      dotAll: true,
    );
    final match = blockRegex.firstMatch(content);
    if (match != null) {
      final block = match.group(2)!;

      // Extract keys and values using single or double quotes
      final kvRegex = RegExp('(\\w+):\\s*[\'"]([^\'"]+)[\'"]');
      for (final kvMatch in kvRegex.allMatches(block)) {
        final key = kvMatch.group(1)!;
        final val = kvMatch.group(2)!;

        final envKey = '${key.toUpperCase()}${platform.toUpperCase()}';
        envUpdates[envKey] = val;
      }
    }
  }

  if (envUpdates.isEmpty) {
    print('No configuration values found in ${sourceFile.path}.');
    return;
  }

  for (var i = 1; i < args.length; i++) {
    final targetFile = File(args[i]);
    String targetContent = '';

    if (targetFile.existsSync()) {
      targetContent = targetFile.readAsStringSync();
    }

    for (final entry in envUpdates.entries) {
      final key = entry.key;
      final val = entry.value;

      final regex = RegExp('^$key=.*', multiLine: true);
      if (regex.hasMatch(targetContent)) {
        targetContent = targetContent.replaceAll(regex, '$key="$val"');
      } else {
        targetContent += '\n$key="$val"';
      }
    }

    // Clean up extra newlines at the start if it was empty
    targetContent = '${targetContent.trim()}\n';
    targetFile.writeAsStringSync(targetContent);
    print('✅ Automatically updated ${targetFile.path}');
  }
}
