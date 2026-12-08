"""Self-update: upgrade fship with the tool that installed it (pipx or pip)."""

import shutil
import subprocess
import sys
from rich.console import Console

from fship.errors import BuildError

console = Console()


def upgrade_command() -> list[str]:
    """Return the command that upgrades this installation."""
    if "pipx" in sys.prefix.replace("\\", "/").split("/") and shutil.which("pipx"):
        return ["pipx", "upgrade", "fship"]
    return [sys.executable, "-m", "pip", "install", "--upgrade", "fship"]


def upgrade_fship() -> None:
    """Upgrade fship in place. Raises BuildError if the upgrade fails."""
    from fship import __version__

    cmd = upgrade_command()
    console.print(f"Current version: {__version__}")
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    try:
        result = subprocess.run(cmd, check=False)
    except FileNotFoundError as e:
        raise BuildError(f"{cmd[0]} not found.") from e
    if result.returncode != 0:
        raise BuildError(f"Upgrade failed: {' '.join(cmd)}")
    console.print("[green]✓[/green] Done. Run `fship version` to see the installed version.")
