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
