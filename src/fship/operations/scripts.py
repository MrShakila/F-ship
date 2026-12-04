"""Run the helper scripts bundled in fship/scripts against the current Flutter project."""

import os
import re
import shutil
import subprocess
from pathlib import Path
from rich.console import Console

from fship.errors import BuildError, ValidationError

console = Console()

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
TEMPLATE_PACKAGE = "lead_management_app"  # package name hardcoded in create_api.dart

# command name -> bundled script file
SCRIPTS = {
    "api": "create_api.dart",
    "envs": "generate_envs.dart",
    "firebase": "bind_firebase.sh",
    "firebase-env": "extract_firebase_env.dart",
    "regen": "generate.sh",
    "rename": "rename_project.sh",
    "app-name": "update_flavors.dart",
    "splash": "create_splash_icon.dart",
    "api-log": "pull_api_log.sh",
}


def package_name(root: Path) -> str:
    m = re.search(r"^name:\s*([A-Za-z0-9_]+)", (root / "pubspec.yaml").read_text(), re.M)
    if not m:
        raise ValidationError("Could not read package name from pubspec.yaml")
    return m.group(1)


def run_script(command: str, args: list[str], root: Path = None) -> int:
    """Run a bundled script with cwd set to the project root. Returns the exit code.

    Dart scripts are copied to .dart_tool/fship/ inside the project while they run, so
    `package:` imports resolve against the project's own dependencies.

    Raises:
        ValidationError: Unknown command or not in a Flutter project
        BuildError: dart or bash is missing
    """
    if command not in SCRIPTS:
        raise ValidationError(f"Unknown script command {command!r}")
    root = root or Path.cwd()
    if not (root / "pubspec.yaml").exists():
        raise ValidationError("pubspec.yaml not found. Run from the Flutter project root.")

    filename = SCRIPTS[command]
    source = SCRIPTS_DIR / filename
    if not source.exists():
        raise BuildError(f"Bundled script missing: {source}")

    env = {**os.environ, "FSHIP_SCRIPTS": str(SCRIPTS_DIR)}

    if filename.endswith(".sh"):
        return _run(["bash", str(source), *args], root, env)

    work_dir = root / ".dart_tool" / "fship"
    work_dir.mkdir(parents=True, exist_ok=True)
    copy = work_dir / filename
    text = source.read_text()
    if filename == "create_api.dart":
        text = text.replace(f"package:{TEMPLATE_PACKAGE}/", f"package:{package_name(root)}/")
    copy.write_text(text)
    try:
        return _run(["dart", "run", str(copy), *args], root, env)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _run(cmd: list[str], cwd: Path, env: dict) -> int:
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        return subprocess.run(cmd, cwd=cwd, env=env, check=False).returncode
    except FileNotFoundError as e:
        raise BuildError(f"{cmd[0]} not found. Install it or add it to PATH.") from e
