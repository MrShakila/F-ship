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
    "view": ["simple_view", "simple_controller", "simple_binding"],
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
        "simple_controller": (f"presentation/controllers/{n}_controller.dart", f"""import 'package:get/get.dart';

class {P}Controller extends GetxController {{
  final isLoading = false.obs;
}}
"""),
        "simple_binding": (f"presentation/bindings/{n}_binding.dart", f"""import 'package:get/get.dart';

import '../controllers/{n}_controller.dart';

class {P}Binding extends Bindings {{
  @override
  void dependencies() {{
    Get.lazyPut(() => {P}Controller());
  }}
}}
"""),
        "simple_view": (f"presentation/views/{n}_view.dart", f"""import 'package:flutter/material.dart';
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
            : const Center(child: Text('{P}')),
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


def _enclosing_list_end(text: str, pos: int) -> int:
    """Return the index of the `]` closing the list that contains `pos`, or -1."""
    depth = 0
    start = -1
    for i in range(pos - 1, -1, -1):
        c = text[i]
        if c == "]":
            depth += 1
        elif c == "[":
            if depth == 0:
                start = i
                break
            depth -= 1
    if start < 0:
        return -1
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i
    return -1


def find_routes_file(root: Path) -> Path | None:
    """Find the file that holds the GetPage list. Prefers app_pages.dart, then main.dart."""
    lib = root / "lib"
    if not lib.is_dir():
        return None
    candidates = []
    for f in lib.rglob("*.dart"):
        if not f.is_file() or f.name.endswith((".g.dart", ".freezed.dart")):
            continue  # directories can be named *.dart, and generated files never hold routes
        if "/features/" in f.as_posix() and f.name != "app_pages.dart":
            continue
        try:
            text = f.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        if "GetPage(" in text or "GetPage<" in text:
            candidates.append(f)
    for preferred in ("app_pages.dart", "main.dart"):
        for f in candidates:
            if f.name == preferred:
                return f
    return candidates[0] if candidates else None


def _add_class_const(text: str, class_name: str, line: str) -> str:
    """Insert `line` as the last member of `abstract class <class_name> {...}`. No-op if the key exists."""
    m = re.search(rf"abstract class {class_name}\s*\{{", text)
    if not m or line.split("=")[0].strip() in text[m.end() :].split("abstract class")[0]:
        return text
    depth, i = 1, m.end()
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    close = i - 1  # index of the class's closing brace
    line_start = text.rfind("\n", 0, close) + 1
    return text[:line_start] + f"  {line}\n" + text[line_start:]


def _route_constant_files(routes: Path) -> list[Path]:
    """Files of the routes library: the routes file plus `part of` siblings (e.g. app_routes.dart)."""
    files = [routes]
    for f in routes.parent.glob("*.dart"):
        if f != routes and f.is_file() and f"part of '{routes.name}'" in f.read_text():
            files.append(f)
    return files


def register_route(name: str, root: Path = None) -> str:
    """Add a GetPage for the feature to the project's GetPage list.

    Returns "added", "exists" (already registered), or "not-found" (no GetPage list found).
    """
    validate_name(name)
    root = root or Path.cwd()
    P = pascal(name)
    pkg = read_package_name(root)
    base = f"package:{pkg}/features/{name}/presentation"
    view_import = f"import '{base}/views/{name}_view.dart';"
    binding_import = f"import '{base}/bindings/{name}_binding.dart';"

    routes = find_routes_file(root)
    if routes is None:
        return "not-found"
    text = routes.read_text()
    key = name.upper()
    if f"name: '/{name}'" in text or f"name: _Paths.{key}" in text or f"{P}View(" in text:
        return "exists"

    # Projects generated by GetX CLI keep route names in `abstract class Routes` / `_Paths`
    const_file = next(
        (f for f in _route_constant_files(routes) if "abstract class _Paths" in f.read_text()),
        None,
    )
    route_name = f"'/{name}'"
    if const_file:
        route_name = f"_Paths.{key}"
        const_text = const_file.read_text()
        const_text = _add_class_const(const_text, "Routes", f"static const {key} = _Paths.{key};")
        const_text = _add_class_const(const_text, "_Paths", f"static const {key} = '/{name.replace('_', '-')}';")
        const_file.write_text(const_text)
        text = routes.read_text()  # the constants may live in the routes file itself

    first = text.find("GetPage(")
    if first < 0:
        first = text.find("GetPage<")
    end = _enclosing_list_end(text, first)
    if end < 0:
        return "not-found"

    line_start = text.rfind("\n", 0, first) + 1
    line = text[line_start:first]
    indent = line[: len(line) - len(line.lstrip())]
    entry = (
        f"{indent}GetPage(\n"
        f"{indent}  name: {route_name},\n"
        f"{indent}  page: () => const {P}View(),\n"
        f"{indent}  binding: {P}Binding(),\n"
        f"{indent}),\n"
    )
    head, tail = text[:end], text[end:]
    body = head.rstrip()
    if not body.endswith((",", "[")):
        body += ","
    gap = head[len(head.rstrip()) :]
    close_indent = gap.rsplit("\n", 1)[-1] if "\n" in gap else ""
    text = body + "\n" + entry + close_indent + tail

    imports = [i for i in (view_import, binding_import) if i not in text]
    if imports:
        last = max((m.end() for m in re.finditer(r"^import .*;[ \t]*$", text, re.MULTILINE)), default=0)
        block = "\n".join(imports)
        text = f"{text[:last]}\n{block}{text[last:]}" if last else f"{block}\n{text}"
    routes.write_text(text)
    console.print(f"[green]✓[/green] Route /{name} registered in {routes.relative_to(root)}")
    return "added"


def route_hint(name: str, pkg: str) -> str:
    P = pascal(name)
    return (
        f"GetPage(\n"
        f"  name: '/{name}',\n"
        f"  page: () => const {P}View(),\n"
        f"  binding: {P}Binding(),\n"
        f")"
    )
