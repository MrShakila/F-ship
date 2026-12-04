"""Scaffold a new API endpoint: model, cancel token, interface, client mapping, provider."""

import re
from pathlib import Path
from rich.console import Console

console = Console()

API_DIR = "lib/infrastructure/dal/services/api"

MODEL_TEMPLATE = """// ignore_for_file: invalid_annotation_target

import 'package:freezed_annotation/freezed_annotation.dart';
import 'package:@@PKG@@/domain/models/parent_base_model/parent_base_model.dart';

part '@@SNAKE@@.freezed.dart';
part '@@SNAKE@@.g.dart';

@freezed
abstract class @@M@@ with _$@@M@@ {
  @JsonSerializable(fieldRename: FieldRename.snake, explicitToJson: true)
  @Implements<ParentBaseModel>()
  const factory @@M@@({
    @JsonKey(name: 'status') @Default('error') String status,
    @JsonKey(name: 'error') String? error,
    // TODO: Define the 'result' field here if there's a specific nested payload.
    // @JsonKey(name: 'result') dynamic result,
  }) = _@@M@@;

  factory @@M@@.fromJson(Map<String, dynamic> json) =>
      _$@@M@@FromJson(json);
}
"""


def to_snake_case(text: str) -> str:
    snake = re.sub(r"[A-Z]", lambda m: "_" + m.group(0).lower(), text)
    return re.sub(r"^_", "", snake, count=1)


def _append_before_last_brace(content: str, addition: str) -> str:
    """Insert `addition` before the final closing brace (replaces `}\\s*$` like the original)."""
    m = re.search(r"\}\s*$", content)
    if not m:
        return content
    return content[: m.start()] + addition + "}\n"


def create_api(
    method: str,
    http_method: str,
    url_path: str,
    return_model: str,
    package: str,
    root: Path = None,
) -> list[str]:
    """Apply the scaffold. Returns the messages printed. Files that don't exist are skipped."""
    root = root or Path.cwd()
    http_method = http_method.lower()
    keys_path = root / API_DIR / "api_cancel_token_keys.dart"
    api_path = root / API_DIR / "api.dart"
    provider_path = root / API_DIR / "api_provider.dart"
    client_path = root / API_DIR / "api_client.dart"

    snake = to_snake_case(return_model)
    folder = snake.replace("_model", "")
    model_path = root / "lib" / "domain" / "models" / folder / f"{snake}.dart"
    model_import = f"import 'package:{package}/domain/models/{folder}/{snake}.dart';"
    custom_model = return_model != "BaseModel"
    done: list[str] = []

    if custom_model and not model_path.exists():
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.write_text(
            MODEL_TEMPLATE.replace("@@PKG@@", package)
            .replace("@@SNAKE@@", snake)
            .replace("@@M@@", return_model)
        )
        done.append(f"Generated Model at {model_path.relative_to(root)}")
        done.append("Make sure to run `fship fix` to generate freezed files.")

    if keys_path.exists():
        content = keys_path.read_text()
        if f"get {method} =>" not in content:
            content = _append_before_last_brace(content, f"  String get {method} => '{method}';\n")
            keys_path.write_text(content)
            done.append(f"Added cancel token to {keys_path.relative_to(root)}")

    if api_path.exists():
        content = api_path.read_text()
        if custom_model and model_import not in content:
            content = f"{model_import}\n{content}"
        if f"Future<{return_model}> {method}(" not in content:
            content = _append_before_last_brace(content, f"  Future<{return_model}> {method}();\n")
            api_path.write_text(content)
            done.append(f"Added abstract method to {api_path.relative_to(root)}")

    if client_path.exists() and custom_model:
        content = client_path.read_text()
        if model_import not in content:
            content = f"{model_import}\n{content}"
        if f"case {return_model}:" not in content:
            content = content.replace(
                "        case String:",
                f"        case {return_model}:\n          return {return_model}.fromJson(json) as T;\n        case String:",
                1,
            )
            client_path.write_text(content)
            done.append(f"Added parser mapping to {client_path.relative_to(root)}")

    if provider_path.exists():
        content = provider_path.read_text()
        if custom_model and model_import not in content:
            content = f"{model_import}\n{content}"
        if f"Future<{return_model}> {method}(" not in content:
            impl = (
                f"  @override\n"
                f"  Future<{return_model}> {method}() => _apiClient.{http_method}(\n"
                f"    '{url_path}',\n"
                f"    cancelToken: updateCancelToken(cancelTokenKeys.{method}),\n"
                f"  );\n"
            )
            content = _append_before_last_brace(content, impl)
            provider_path.write_text(content)
            done.append(f"Added implementation to {provider_path.relative_to(root)}")

    for line in done:
        console.print(f"[green]✓[/green] {line}")
    return done
