"""GetX CLI (get_cli) integration: install on demand and pass commands through."""

import os
import shutil
import subprocess
from pathlib import Path
from rich.console import Console

from fship.errors import BuildError

console = Console()

PACKAGE = "get_cli"
BINARY = "get"


def find_get() -> str | None:
    """Locate the `get` executable on PATH or in the pub global cache."""
    found = shutil.which(BINARY)
    if found:
        return found
    cached = Path(os.environ.get("PUB_CACHE", Path.home() / ".pub-cache")) / "bin" / BINARY
    return str(cached) if cached.exists() else None


def ensure_get_cli() -> str:
    """Return the path to `get`, installing get_cli with dart pub global activate if missing.

    Raises:
        BuildError: If dart is missing or the install fails
    """
    path = find_get()
    if path:
        return path

    cmd = ["dart", "pub", "global", "activate", PACKAGE]
    console.print(f"[yellow]GetX CLI not found. Installing {PACKAGE}...[/yellow]")
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        result = subprocess.run(cmd, check=False)
    except FileNotFoundError as e:
        raise BuildError("Dart not found. Install Flutter SDK or add to PATH.") from e
    if result.returncode != 0:
        raise BuildError(f"Failed to install {PACKAGE}")

    path = find_get()
    if not path:
        raise BuildError(
            f"{PACKAGE} installed but `{BINARY}` was not found. "
            "Add ~/.pub-cache/bin to your PATH."
        )
    console.print(f"[green]✓[/green] Installed {PACKAGE}")
    return path


def run_get(args: list[str]) -> int:
    """Run `get <args>` with live output. Returns the exit code."""
    path = ensure_get_cli()
    return subprocess.run([path, *args], check=False).returncode
