import 'dart:io';

String toSnakeCase(String text) {
  return text
      .replaceAllMapped(RegExp(r'[A-Z]'), (match) {
        return '_${match.group(0)!.toLowerCase()}';
      })
      .replaceFirst(RegExp(r'^_'), '');
}

void main() async {
  print('==========================================================');
  print('🚀 Auto API Creator 🚀');
  print('==========================================================');

  stdout.write('Enter Method Name (e.g., getUserDetails): ');
  final methodName = stdin.readLineSync()?.trim();
  if (methodName == null || methodName.isEmpty) return;

  stdout.write('Enter HTTP Method (get/post/put/delete): ');
  final httpMethod = stdin.readLineSync()?.trim().toLowerCase();
  if (httpMethod == null || httpMethod.isEmpty) return;

  stdout.write('Enter Endpoint URL (e.g., /api/user): ');
  final urlPath = stdin.readLineSync()?.trim();
  if (urlPath == null || urlPath.isEmpty) return;

  stdout.write('Enter Return Model (e.g., BaseModel, AppUserModel): ');
  final returnModel = stdin.readLineSync()?.trim();
  if (returnModel == null || returnModel.isEmpty) return;

  // Paths
  final keysPath =
      'lib/infrastructure/dal/services/api/api_cancel_token_keys.dart';
  final apiPath = 'lib/infrastructure/dal/services/api/api.dart';
  final providerPath = 'lib/infrastructure/dal/services/api/api_provider.dart';

  final snakeCaseModel = toSnakeCase(returnModel);
  final folderName = snakeCaseModel.replaceAll('_model', '');
  final modelPath = 'lib/domain/models/$folderName/$snakeCaseModel.dart';
  final modelImport =
      "import 'package:lead_management_app/domain/models/$folderName/$snakeCaseModel.dart';";

  // 0. Scaffold Model if it doesn't exist (and not BaseModel)
  if (returnModel != 'BaseModel') {
    final modelFile = File(modelPath);
    if (!modelFile.existsSync()) {
      modelFile.createSync(recursive: true);
      modelFile.writeAsStringSync('''
// ignore_for_file: invalid_annotation_target

import 'package:freezed_annotation/freezed_annotation.dart';
import 'package:lead_management_app/domain/models/parent_base_model/parent_base_model.dart';

part '$snakeCaseModel.freezed.dart';
part '$snakeCaseModel.g.dart';

@freezed
abstract class $returnModel with _\$$returnModel {
  @JsonSerializable(fieldRename: FieldRename.snake, explicitToJson: true)
  @Implements<ParentBaseModel>()
  const factory $returnModel({
    @JsonKey(name: 'status') @Default('error') String status,
    @JsonKey(name: 'error') String? error,
    // TODO: Define the 'result' field here if there's a specific nested payload.
    // @JsonKey(name: 'result') dynamic result,
  }) = _$returnModel;

  factory $returnModel.fromJson(Map<String, dynamic> json) =>
      _\$${returnModel}FromJson(json);
}
''');
      print('✅ Generated Model at $modelPath');
      print(
        '⚠️ Make sure to run `dart run build_runner build -d` to generate freezed files.',
      );
    }
  }

  // 1. Add Cancel Token Key
  final keysFile = File(keysPath);
  if (keysFile.existsSync()) {
    var content = keysFile.readAsStringSync();
    if (!content.contains('get $methodName =>')) {
      content = content.replaceFirst(
        RegExp(r'\}\s*$'),
        "  String get $methodName => '$methodName';\n}\n",
      );
      keysFile.writeAsStringSync(content);
      print('✅ Added cancel token to $keysPath');
    }
  }

  // 2. Add to api.dart interface
  final apiFile = File(apiPath);
  if (apiFile.existsSync()) {
    var content = apiFile.readAsStringSync();
    if (!content.contains(modelImport) && returnModel != 'BaseModel') {
      content = "$modelImport\n$content";
    }
    if (!content.contains('Future<$returnModel> $methodName(')) {
      content = content.replaceFirst(
        RegExp(r'\}\s*$'),
        "  Future<$returnModel> $methodName();\n}\n",
      );
      apiFile.writeAsStringSync(content);
      print('✅ Added abstract method to $apiPath');
    }
  }

  // 2.5 Add mapping to api_client.dart
  final apiClientPath = 'lib/infrastructure/dal/services/api/api_client.dart';
  final apiClientFile = File(apiClientPath);
  if (apiClientFile.existsSync() && returnModel != 'BaseModel') {
    var content = apiClientFile.readAsStringSync();
    if (!content.contains(modelImport)) {
      content = "$modelImport\n$content";
    }
    if (!content.contains('case $returnModel:')) {
      content = content.replaceFirst(
        "        case String:",
        "        case $returnModel:\n          return $returnModel.fromJson(json) as T;\n        case String:",
      );
      apiClientFile.writeAsStringSync(content);
      print('✅ Added parser mapping to $apiClientPath');
    }
  }

  // 3. Add to api_provider.dart
  final providerFile = File(providerPath);
  if (providerFile.existsSync()) {
    var content = providerFile.readAsStringSync();
    if (!content.contains(modelImport) && returnModel != 'BaseModel') {
      content = "$modelImport\n$content";
    }
    if (!content.contains('Future<$returnModel> $methodName(')) {
      final implementation =
          '''
  @override
  Future<$returnModel> $methodName() => _apiClient.$httpMethod(
    '$urlPath',
    cancelToken: updateCancelToken(cancelTokenKeys.$methodName),
  );
''';
      content = content.replaceFirst(RegExp(r'\}\s*$'), "$implementation}\n");
      providerFile.writeAsStringSync(content);
      print('✅ Added implementation to $providerPath');
    }
  }

  print('==========================================================');
  print('🎉 API generation complete! You can run dart fix --apply if needed.');
  print('==========================================================');
}
