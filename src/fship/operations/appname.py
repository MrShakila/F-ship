"""Rename the app: display name, flavor names, bundle id and Dart package name."""

import re
import subprocess
from pathlib import Path
from rich.console import Console
from rich.prompt import Prompt

from fship.errors import BuildError, ValidationError

console = Console()

DART_PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
BUNDLE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def update_flavor_names(app_name: str, root: Path = None) -> None:
    """Set the app_name string per Android flavor and restore the manifest label."""
    root = root or Path.cwd()

    gradle = root / "android" / "app" / "build.gradle"
    if gradle.exists():
        content = gradle.read_text()
        for suffix in ("Dev", "QA", "UAT"):
            content = re.sub(
                rf'resValue "string", "app_name", ".* {suffix}"',
                lambda _m, s=suffix: f'resValue "string", "app_name", "{app_name} {s}"',
                content,
            )
        content = re.sub(
            r'(prod\s*\{[^}]*resValue "string", "app_name", ")[^"]+(")',
            lambda m: f"{m.group(1)}{app_name}{m.group(2)}",
            content,
        )
        gradle.write_text(content)
        console.print("[green]✓[/green] Updated android/app/build.gradle product flavors.")
    else:
        console.print("[yellow]⚠ android/app/build.gradle not found (Kotlin build.gradle.kts is not supported), skipped.[/yellow]")

    manifest = root / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
    if manifest.exists():
        content = re.sub(r'android:label="[^"]+"', 'android:label="@string/app_name"', manifest.read_text())
        manifest.write_text(content)
        console.print("[green]✓[/green] Restored AndroidManifest.xml to use flavor-based @string/app_name.")


def rename_dart_package(new_name: str, root: Path = None) -> str:
    """Change `name:` in pubspec.yaml and package: imports in lib/ and test/. Returns the old name."""
    root = root or Path.cwd()
    if not DART_PACKAGE_RE.match(new_name):
        raise ValidationError(f"Invalid Dart package name {new_name!r}. Use snake_case.")

    pubspec = root / "pubspec.yaml"
    text = pubspec.read_text()
    m = re.search(r"^name:\s*(\S+)", text, re.MULTILINE)
    if not m:
        raise ValidationError("Could not read package name from pubspec.yaml")
    old = m.group(1)

    pubspec.write_text(re.sub(rf"^name: {re.escape(old)}", f"name: {new_name}", text, count=1, flags=re.MULTILINE))
    for folder in ("lib", "test"):
        for dart in (root / folder).rglob("*.dart") if (root / folder).is_dir() else []:
            content = dart.read_text()
            updated = content.replace(f"package:{old}/", f"package:{new_name}/")
            if updated != content:
                dart.write_text(updated)
    return old


def _run(cmd: list[str], root: Path) -> None:
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        result = subprocess.run(cmd, cwd=root, check=False)
    except FileNotFoundError as e:
        raise BuildError(f"{cmd[0]} not found. Install the Flutter SDK or add it to PATH.") from e
    if result.returncode != 0:
        raise BuildError(f"Command failed: {' '.join(cmd)}")


def rename_project(root: Path = None) -> None:
    """Interactive rename: display name, bundle id and Dart package name. Empty answers skip a step."""
    root = root or Path.cwd()
    console.rule("[bold]App Renamer[/bold]")
    console.print("[dim]Changes the display name and bundle ID across platforms. Leave a prompt empty to skip it.[/dim]")

    app_name = Prompt.ask("New App Display Name (e.g. My Awesome App)", default="")
    package_id = Prompt.ask("New Package ID / Bundle ID (e.g. com.company.app)", default="")
    dart_package = Prompt.ask("New Dart package name (snake_case, e.g. lead_management_app)", default="")

    if package_id and not BUNDLE_RE.match(package_id):
        raise ValidationError(f"Invalid bundle id: {package_id!r}")
    if dart_package and not DART_PACKAGE_RE.match(dart_package):
        raise ValidationError(f"Invalid Dart package name: {dart_package!r}")

    if dart_package:
        old = rename_dart_package(dart_package, root)
        console.print(f"[green]✓[/green] Dart package renamed: {old} → {dart_package}")

    if app_name:
        console.print(f"Changing App Display Name to: {app_name} ...")
        _run(["flutter", "pub", "run", "rename_app:main", f"all={app_name}"], root)
        update_flavor_names(app_name, root)

    if package_id:
        console.print(f"Changing Package ID to: {package_id} ...")
        _run(["flutter", "pub", "run", "change_app_package_name:main", package_id], root)

    console.print("\n[green]✓ App renamed.[/green]")
    if package_id:
        console.print("[dim]Package ID changed. Run `fship sync` to reconfigure Firebase and your .env files.[/dim]")
