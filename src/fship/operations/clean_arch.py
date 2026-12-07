"""Clean architecture feature scaffolding (GetX flavored).

Layout: lib/features/<name>/{data,domain,presentation}/...
"""

import re
from pathlib import Path
from rich.console import Console

from fship.errors import ValidationError

console = Console()

FEATURES_DIR = "lib/features"
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")

# kind -> template keys it generates
KINDS = {
    "feature": ["entity", "model", "repository", "repository_impl", "usecase", "controller", "binding", "view"],
    "view": ["view"],
    "controller": ["controller"],
    "binding": ["binding"],
    "usecase": ["usecase"],
    "repository": ["repository", "repository_impl"],
    "model": ["entity", "model"],
}


def pascal(name: str) -> str:
    return "".join(p.capitalize() for p in name.split("_"))


def validate_name(name: str) -> str:
    if not NAME_RE.match(name):
        raise ValidationError(
            f"Invalid name {name!r}. Use snake_case: lowercase letters, digits, underscores (e.g. user_profile)."
        )
    return name


def read_package_name(root: Path) -> str:
    pubspec = root / "pubspec.yaml"
    if not pubspec.exists():
        raise ValidationError("pubspec.yaml not found. Run from the Flutter project root.")
    m = re.search(r"^name:\s*([A-Za-z0-9_]+)", pubspec.read_text(), re.M)
    if not m:
        raise ValidationError("Could not read package name from pubspec.yaml")
    return m.group(1)


def _files(name: str, pkg: str) -> dict[str, tuple[str, str]]:
    """Return {key: (relative path, content)} for a feature."""
    n, P = name, pascal(name)
    base = f"package:{pkg}/features/{n}"
    return {
        "entity": (f"domain/entities/{n}_entity.dart", f"""class {P}Entity {{
  const {P}Entity({{required this.id}});

  final String id;
}}
"""),
        "model": (f"data/models/{n}_model.dart", f"""import '../../domain/entities/{n}_entity.dart';

class {P}Model extends {P}Entity {{
  const {P}Model({{required super.id}});

  factory {P}Model.fromJson(Map<String, dynamic> json) =>
      {P}Model(id: json['id'] as String);

  Map<String, dynamic> toJson() => {{'id': id}};
}}
"""),
        "repository": (f"domain/repositories/{n}_repository.dart", f"""import '../entities/{n}_entity.dart';

abstract class {P}Repository {{
  Future<{P}Entity> get{P}();
}}
"""),
        "repository_impl": (f"data/repositories/{n}_repository_impl.dart", f"""import '../../domain/entities/{n}_entity.dart';
import '../../domain/repositories/{n}_repository.dart';

class {P}RepositoryImpl implements {P}Repository {{
  @override
  Future<{P}Entity> get{P}() async {{
    // TODO: fetch from a data source and map to {P}Model.
    throw UnimplementedError();
  }}
}}
"""),
        "usecase": (f"domain/usecases/get_{n}_usecase.dart", f"""import '../entities/{n}_entity.dart';
import '../repositories/{n}_repository.dart';

class Get{P}UseCase {{
  Get{P}UseCase(this._repository);

  final {P}Repository _repository;

  Future<{P}Entity> call() => _repository.get{P}();
}}
"""),
        "controller": (f"presentation/controllers/{n}_controller.dart", f"""import 'package:get/get.dart';

import '../../domain/entities/{n}_entity.dart';
import '../../domain/usecases/get_{n}_usecase.dart';

class {P}Controller extends GetxController {{
  {P}Controller(this._get{P});

  final Get{P}UseCase _get{P};

  final item = Rxn<{P}Entity>();
  final isLoading = false.obs;

  Future<void> load() async {{
    isLoading.value = true;
    try {{
      item.value = await _get{P}();
    }} finally {{
      isLoading.value = false;
    }}
  }}
}}
"""),
        "binding": (f"presentation/bindings/{n}_binding.dart", f"""import 'package:get/get.dart';

import '../../data/repositories/{n}_repository_impl.dart';
import '../../domain/repositories/{n}_repository.dart';
import '../../domain/usecases/get_{n}_usecase.dart';
import '../controllers/{n}_controller.dart';

class {P}Binding extends Bindings {{
  @override
  void dependencies() {{
    Get.lazyPut<{P}Repository>(() => {P}RepositoryImpl());
    Get.lazyPut(() => Get{P}UseCase(Get.find<{P}Repository>()));
    Get.lazyPut(() => {P}Controller(Get.find<Get{P}UseCase>()));
  }}
}}
"""),
        "view": (f"presentation/views/{n}_view.dart", f"""import 'package:flutter/material.dart';
import 'package:get/get.dart';

import '../controllers/{n}_controller.dart';

class {P}View extends GetView<{P}Controller> {{
  const {P}View({{super.key}});

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(title: const Text('{P}')),
      body: Obx(
        () => controller.isLoading.value
            ? const Center(child: CircularProgressIndicator())
            : Center(child: Text(controller.item.value?.id ?? '{P}')),
      ),
    );
  }}
}}
"""),
    }


def create_clean(kind: str, name: str, force: bool = False, root: Path = None) -> list[Path]:
    """Generate files for `kind` of feature `name`. Returns paths written.

    Never overwrites existing files unless force is set.
    """
    if kind not in KINDS:
        raise ValidationError(f"Unknown kind {kind!r}. Choose: {', '.join(KINDS)}")
    validate_name(name)
    root = root or Path.cwd()
    pkg = read_package_name(root)
    files = _files(name, pkg)

    written = []
    for key in KINDS[kind]:
        rel, content = files[key]
        path = root / FEATURES_DIR / name / rel
        if path.exists() and not force:
            console.print(f"[yellow]⚠ skipped (exists):[/yellow] {path.relative_to(root)}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        console.print(f"[green]✓[/green] {path.relative_to(root)}")
        written.append(path)
    return written


WIDGET_TEMPLATE = """import 'package:flutter/material.dart';
import 'package:get/get.dart';

import '@@N@@_controller.dart';

class @@P@@ extends StatelessWidget {
  const @@P@@({super.key, this.tag});

  /// Use a different tag per instance when the widget appears more than once.
  final String? tag;

  @override
  Widget build(BuildContext context) {
    return GetBuilder<@@P@@Controller>(
      init: @@P@@Controller(),
      tag: tag,
      builder: (controller) {
        // Read state from `controller` and wrap reactive parts in Obx(() => ...).
        return const SizedBox.shrink();
      },
    );
  }
}
"""

WIDGET_CONTROLLER_TEMPLATE = """import 'package:get/get.dart';

class @@P@@Controller extends GetxController {
  // Add observables (.obs) and methods for this widget here.
}
"""


def create_widget(name: str, feature: str = None, force: bool = False, root: Path = None) -> list[Path]:
    """Create a widget with its own controller (GetBuilder + <Name>Controller).

    Shared: lib/core/widgets/<name>/. With a feature:
    lib/features/<feature>/presentation/widgets/<name>/.
    Never overwrites existing files unless force is set.
    """
    validate_name(name)
    if feature:
        validate_name(feature)
    root = root or Path.cwd()
    if not (root / "pubspec.yaml").exists():
        raise ValidationError("pubspec.yaml not found. Run from the Flutter project root.")

    base = root / FEATURES_DIR / feature / "presentation" / "widgets" if feature else root / "lib" / "core" / "widgets"
    folder = base / name
    P = pascal(name)
    files = {
        folder / f"{name}.dart": WIDGET_TEMPLATE.replace("@@P@@", P).replace("@@N@@", name),
        folder / f"{name}_controller.dart": WIDGET_CONTROLLER_TEMPLATE.replace("@@P@@", P),
    }

    written = []
    for path, content in files.items():
        if path.exists() and not force:
            console.print(f"[yellow]⚠ skipped (exists):[/yellow] {path.relative_to(root)}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        console.print(f"[green]✓[/green] {path.relative_to(root)}")
        written.append(path)
    return written


def route_hint(name: str, pkg: str) -> str:
    P = pascal(name)
    return (
        f"GetPage(\n"
        f"  name: '/{name}',\n"
        f"  page: () => const {P}View(),\n"
        f"  binding: {P}Binding(),\n"
        f")"
    )
