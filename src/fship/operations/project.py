"""Create a new Flutter project with GetX and a clean architecture starter feature."""

import subprocess
from pathlib import Path
from rich.console import Console

from fship.errors import BuildError, ValidationError
from fship.operations.clean_arch import create_clean, validate_name, pascal

console = Console()

MAIN_DART = """import 'package:flutter/material.dart';
import 'package:get/get.dart';

import 'features/home/presentation/bindings/home_binding.dart';
import 'features/home/presentation/views/home_view.dart';

void main() {
  runApp(const App());
}

class App extends StatelessWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context) {
    return GetMaterialApp(
      title: '%TITLE%',
      initialRoute: '/home',
      getPages: [
        GetPage(
          name: '/home',
          page: () => const HomeView(),
          binding: HomeBinding(),
        ),
      ],
    );
  }
}
"""

WIDGET_TEST = """import 'package:flutter_test/flutter_test.dart';

import 'package:%PKG%/main.dart';

void main() {
  testWidgets('app starts on the home view', (tester) async {
    await tester.pumpWidget(const App());
    await tester.pumpAndSettle();
    expect(find.text('Home'), findsWidgets);
  });
}
"""


def _run(cmd: list[str], cwd: Path = None) -> None:
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        result = subprocess.run(cmd, cwd=cwd, check=False)
    except FileNotFoundError as e:
        raise BuildError(f"{cmd[0]} not found. Install the Flutter SDK or add it to PATH.") from e
    if result.returncode != 0:
        raise BuildError(f"Command failed: {' '.join(cmd)}")


def create_project(name: str, org: str, parent: Path = None) -> Path:
    """flutter create, add get, scaffold the home feature and wire main.dart.

    Returns the new project directory.
    """
    validate_name(name)
    parent = parent or Path.cwd()
    project = parent / name
    if project.exists():
        raise ValidationError(f"{project} already exists")

    _run(["flutter", "create", "--org", org, name], cwd=parent)
    _run(["flutter", "pub", "add", "get"], cwd=project)

    console.print("\n[bold blue]→[/bold blue] Scaffold clean architecture (home feature)")
    create_clean("feature", "home", root=project)

    (project / "lib" / "main.dart").write_text(MAIN_DART.replace("%TITLE%", pascal(name)))
    (project / "test" / "widget_test.dart").write_text(WIDGET_TEST.replace("%PKG%", name))
    console.print("[green]✓[/green] lib/main.dart and test/widget_test.dart wired to HomeView")
    return project


GRADLE_KTS_FLAVORS = """    flavorDimensions += "default"
    productFlavors {
%BODY%    }

"""
GRADLE_GROOVY_FLAVORS = """    flavorDimensions "default"
    productFlavors {
%BODY%    }

"""


def _gradle_body(flavors: list[str], kts: bool) -> str:
    out = ""
    for f in flavors:
        suffix = "" if f == "prod" else f".{f}"
        if kts:
            out += f'        create("{f}") {{\n            dimension = "default"\n'
            if suffix:
                out += f'            applicationIdSuffix = "{suffix}"\n'
        else:
            out += f'        {f} {{\n            dimension "default"\n'
            if suffix:
                out += f'            applicationIdSuffix "{suffix}"\n'
        out += "        }\n"
    return out


def patch_android_flavors(root: Path, flavors: list[str]) -> bool:
    """Add productFlavors to android/app/build.gradle(.kts). Returns True if patched."""
    for filename, kts in (("build.gradle.kts", True), ("build.gradle", False)):
        gradle = root / "android" / "app" / filename
        if gradle.exists():
            break
    else:
        console.print("[yellow]⚠ android/app/build.gradle(.kts) not found, skipped Android flavors[/yellow]")
        return False

    text = gradle.read_text()
    if "productFlavors" in text:
        console.print(f"[yellow]⚠ {gradle.relative_to(root)} already has productFlavors, skipped[/yellow]")
        return False
    if "    buildTypes {" not in text:
        console.print(f"[yellow]⚠ Could not find buildTypes in {gradle.relative_to(root)}, add flavors manually[/yellow]")
        return False

    template = GRADLE_KTS_FLAVORS if kts else GRADLE_GROOVY_FLAVORS
    block = template.replace("%BODY%", _gradle_body(flavors, kts))
    gradle.write_text(text.replace("    buildTypes {", block + "    buildTypes {", 1))
    console.print(f"[green]✓[/green] {gradle.relative_to(root)}: flavors {', '.join(flavors)}")
    return True


def write_entrypoints(root: Path, flavors: list[str]) -> None:
    for f in flavors:
        path = root / "lib" / f"main_{f}.dart"
        if path.exists():
            console.print(f"[yellow]⚠ skipped (exists):[/yellow] lib/main_{f}.dart")
            continue
        path.write_text("import 'main.dart' as app;\n\nvoid main() => app.main();\n")
        console.print(f"[green]✓[/green] lib/main_{f}.dart")


def flavor_config(flavors: list[str]) -> dict:
    return {
        "flavors": {
            f: {
                "firebase_app_id_env_android": "APPIDANDROID",
                "firebase_app_id_env_ios": "APPIDIOS",
                "entrypoint": f"lib/main_{f}.dart",
                "apk_path": f"build/app/outputs/flutter-apk/app-{f}-release.apk",
                "ipa_path": f"build/ios/ipa/fship-{f}-release.ipa",
                "groups": "testers",
            }
            for f in flavors
        }
    }


def parse_flavors(raw: str) -> list[str]:
    flavors = [f.strip() for f in raw.split(",") if f.strip()]
    if not flavors:
        raise ValidationError("At least one flavor is required")
    for f in flavors:
        validate_name(f)
    return list(dict.fromkeys(flavors))


def setup_flavors(root: Path, flavors: list[str], write_config: bool = True) -> None:
    """Entrypoints, Android productFlavors and .config/fship.json for the flavors."""
    import json

    write_entrypoints(root, flavors)
    patch_android_flavors(root, flavors)
    if write_config:
        cfg_dir = root / ".config"
        cfg_file = cfg_dir / "fship.json"
        if cfg_file.exists():
            console.print(f"[yellow]⚠ {cfg_file.relative_to(root)} exists, left unchanged[/yellow]")
        else:
            cfg_dir.mkdir(exist_ok=True)
            cfg_file.write_text(json.dumps(flavor_config(flavors), indent=2))
            console.print(f"[green]✓[/green] {cfg_file.relative_to(root)}")
    console.print("[dim]iOS: add matching schemes/configurations in Xcode (not automated).[/dim]")
