"""FlutterFire configuration for sandbox and live projects, writing keys into .env files."""

import re
import shutil
import subprocess
from pathlib import Path
from rich.console import Console
from rich.prompt import Prompt

from fship.errors import BuildError, ValidationError
from fship.operations.envs import extract_firebase_env

console = Console()

CONFIG_FILE = ".firebase_config"
OUT_DIR = "lib/infrastructure/config"
PLATFORMS = "android,ios,macos,web,windows"
BUNDLE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")
PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")

# (env name, uses sandbox project, bundle id suffix, ios config folder)
ENVS = [
    ("dev", True, ".dev", "dev"),
    ("qa", True, ".qa", "qa"),
    ("uat", True, ".uat", "uat"),
    ("prod", False, "", "live"),
]


def load_config(root: Path) -> dict[str, str]:
    path = root / CONFIG_FILE
    if not path.exists():
        return {}
    config = {}
    for line in path.read_text().splitlines():
        m = re.match(r'^([A-Z_]+)="?(.*?)"?$', line.strip())
        if m:
            config[m.group(1)] = m.group(2)
    return config


def save_config(root: Path, config: dict[str, str]) -> None:
    lines = [f'{k}="{config[k]}"' for k in ("SANDBOX_PROJECT", "LIVE_PROJECT", "BUNDLE_ID")]
    (root / CONFIG_FILE).write_text("\n".join(lines) + "\n")


def _run(cmd: list[str], root: Path) -> None:
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        result = subprocess.run(cmd, cwd=root, check=False)
    except FileNotFoundError as e:
        raise BuildError(f"{cmd[0]} not found. Install it (dart pub global activate flutterfire_cli).") from e
    if result.returncode != 0:
        raise BuildError(f"Command failed: {' '.join(cmd)}")


def bind_firebase(root: Path = None) -> None:
    """Configure FlutterFire for dev, qa, uat (sandbox) and prod (live), then fill .env files.

    Raises:
        ValidationError: Invalid project or bundle id
        BuildError: A flutterfire or dart command fails
    """
    root = root or Path.cwd()
    console.rule("[bold]Firebase Binder[/bold]")
    console.print("[dim]Make sure you are logged into the Firebase CLI first: firebase login[/dim]")

    config = load_config(root)
    if config:
        console.print(f"Loading existing configuration from {CONFIG_FILE}...")
    if not config.get("SANDBOX_PROJECT"):
        config["SANDBOX_PROJECT"] = Prompt.ask("Sandbox Firebase Project ID (for dev, qa, uat)")
    if not config.get("LIVE_PROJECT"):
        config["LIVE_PROJECT"] = Prompt.ask("Live Firebase Project ID (for prod)")
    if not config.get("BUNDLE_ID"):
        config["BUNDLE_ID"] = Prompt.ask("Base App Bundle ID / Package Name (e.g. com.example.app)")

    for key in ("SANDBOX_PROJECT", "LIVE_PROJECT"):
        if not PROJECT_RE.match(config[key]):
            raise ValidationError(f"Invalid Firebase project id: {config[key]!r}")
    if not BUNDLE_RE.match(config["BUNDLE_ID"]):
        raise ValidationError(f"Invalid bundle id: {config['BUNDLE_ID']!r}")

    save_config(root, config)
    console.print(f"Using Bundle ID: {config['BUNDLE_ID']}")
    console.print(f"Configuration saved to {CONFIG_FILE}. Edit or delete it to change these later.")

    out_dir = root / OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    temps = {}

    for i, (env, sandbox, suffix, ios_folder) in enumerate(ENVS, 1):
        project = config["SANDBOX_PROJECT"] if sandbox else config["LIVE_PROJECT"]
        bundle = config["BUNDLE_ID"] + suffix
        console.print(f"\n[bold blue]→[/bold blue] {i}/{len(ENVS)} Configuring {env.upper()} ({project})")
        temp = out_dir / f"firebase_options_{env}_temp.dart"
        temps[env] = temp
        _run(
            [
                "flutterfire", "configure", "-y",
                f"--project={project}",
                f"--out={temp.relative_to(root)}",
                f"--platforms={PLATFORMS}",
                f"--ios-bundle-id={bundle}",
                f"--macos-bundle-id={bundle}",
                f"--android-app-id={bundle}",
            ],
            root,
        )
        plist = root / "ios" / "Runner" / "GoogleService-Info.plist"
        target = root / "ios" / "firebaseConfig" / ios_folder
        target.mkdir(parents=True, exist_ok=True)
        if plist.exists():
            shutil.copy(plist, target / "GoogleService-Info.plist")

    console.print("\n[bold]Extracting keys into your .env files...[/bold]")
    for env, temp in temps.items():
        env_file = root / f".env.{env}"
        env_file.touch()
        extract_firebase_env(temp, [env_file])
        temp.unlink(missing_ok=True)

    console.print("\n[green]✓ All .env files updated with Firebase keys.[/green]")
    console.print("[dim]Next: fship fix[/dim]")
