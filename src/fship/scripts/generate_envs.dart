import 'dart:io';

void main() async {
  final file = File('.env.example');
  if (!file.existsSync()) {
    print(
      '.env.example not found. Please create it at the root of the project.',
    );
    return;
  }

  final lines = file.readAsLinesSync();
  final keys = <String>[];
  for (var line in lines) {
    line = line.trim();
    if (line.isNotEmpty && !line.startsWith('#')) {
      final parts = line.split('=');
      if (parts.isNotEmpty) {
        keys.add(parts.first.trim());
      }
    }
  }

  // Helper to map .env ALL_CAPS keys to Dart variable names
  String getDartVarName(String key) {
    if (key == 'DEVTOKENA') return 'devTokenA';
    if (key == 'DEVTOKENI') return 'devTokenI';
    return key.toLowerCase();
  }

  final envs = [
    {
      'name': 'DevEnv',
      'path': '.env.dev',
      'folder': 'env.dev',
      'file': 'env.dev.dart',
      'flavor': 'Flavor.dev',
    },
    {
      'name': 'ProdEnv',
      'path': '.env.prod',
      'folder': 'env.prod',
      'file': 'env.prod.dart',
      'flavor': 'Flavor.prod',
    },
    {
      'name': 'QaEnv',
      'path': '.env.qa',
      'folder': 'env.qa',
      'file': 'env.qa.dart',
      'flavor': 'Flavor.qa',
    },
    {
      'name': 'UatEnv',
      'path': '.env.uat',
      'folder': 'env.uat',
      'file': 'env.uat.dart',
      'flavor': 'Flavor.uat',
    },
  ];

  for (final env in envs) {
    final buffer = StringBuffer();
    buffer.writeln("import 'package:envied/envied.dart';");
    buffer.writeln("");
    buffer.writeln("part '${env['file']!.replaceFirst('.dart', '.g.dart')}';");
    buffer.writeln("");
    buffer.writeln(
      "@Envied(name: '${env['name']}', path: '${env['path']}', requireEnvFile: true)",
    );
    buffer.writeln("abstract class ${env['name']} {");

    for (var i = 0; i < keys.length; i++) {
      final key = keys[i];
      final varName = getDartVarName(key);
      buffer.writeln("  @EnviedField(varName: '$key', obfuscate: true)");
      buffer.writeln("  static String $varName = _${env['name']}.$varName;");
      if (i < keys.length - 1) {
        buffer.writeln("");
      }
    }

    buffer.writeln("}");

    final dir = Directory('lib/infrastructure/config/env/${env['folder']}');
    if (!dir.existsSync()) {
      dir.createSync(recursive: true);
    }

    final outFile = File('${dir.path}/${env['file']}');
    outFile.writeAsStringSync(buffer.toString());
    print('Generated ${outFile.path}');
  }

  // Generate env.dart
  final envBuffer = StringBuffer();
  envBuffer.writeln("// Master env.dart file generated dynamically");
  envBuffer.writeln("");
  envBuffer.writeln(
    "import 'package:lead_management_app/infrastructure/config/app.dart';",
  );
  envBuffer.writeln(
    "import 'package:lead_management_app/domain/enums/flavor.dart';",
  );
  for (final env in envs) {
    envBuffer.writeln("import '${env['folder']}/${env['file']}';");
  }
  envBuffer.writeln("");
  envBuffer.writeln("class Env {");

  for (var i = 0; i < keys.length; i++) {
    final key = keys[i];
    final varName = getDartVarName(key);
    envBuffer.writeln("  static String get $varName {");
    envBuffer.writeln("    switch (App.config.flavor) {");
    for (final env in envs) {
      envBuffer.writeln("      case ${env['flavor']}:");
      envBuffer.writeln("        return ${env['name']}.$varName;");
    }
    envBuffer.writeln("    }");
    envBuffer.writeln("  }");
    if (i < keys.length - 1) {
      envBuffer.writeln("");
    }
  }

  envBuffer.writeln("}");

  final masterOutFile = File('lib/infrastructure/config/env/env.dart');
  masterOutFile.writeAsStringSync(envBuffer.toString());
  print('Generated ${masterOutFile.path}');
}
