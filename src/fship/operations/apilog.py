"""Pull api_log.txt from a device or simulator and split it into one file per API."""

import os
import re
import shutil
import subprocess
from pathlib import Path
from rich.console import Console

from fship.errors import BuildError, ValidationError

console = Console()

DEFAULT_APP_ID_BASE = "com.brownsgroup.leads"
FLAVORS = {"dev", "qa", "uat"}
SEPARATOR = "=" * 72


def _app_id(flavor: str) -> str:
    base = os.environ.get("FSHIP_APP_ID_BASE", DEFAULT_APP_ID_BASE)
    return f"{base}.{flavor}"


def split_api_log(log: Path, apis_dir: Path) -> int:
    """Write one file per API path into apis_dir. Returns the number of files."""
    if apis_dir.exists():
        shutil.rmtree(apis_dir)
    apis_dir.mkdir(parents=True)

    entry: list[str] = []
    name = ""
    line_no = 0

    def flush() -> None:
        if entry and name:
            with open(apis_dir / f"{name}.txt", "a") as f:
                f.write("".join(entry))

    for raw in log.read_text().splitlines():
        if raw == SEPARATOR:
            flush()
            entry, name, line_no = [], "", 0
        entry.append(raw + "\n")
        line_no += 1
        if line_no == 3:
            path = re.sub(r"\?.*", "", raw)
            path = re.sub(r"^https?://[^/]+", "", path)
            path = re.sub(r"^/leads/api/v[0-9.]+", "", path)
            path = re.sub(r"^/", "", path)
            name = path.replace("/", "_")
    flush()
    return len(list(apis_dir.iterdir()))


def pull_api_log(flavor: str = "dev", platform: str = "android", clear: bool = False, root: Path = None) -> Path:
    """Copy api_log.txt from the device into logs/api_log.txt and split it per API.

    Raises:
        ValidationError: Unknown flavor or platform
        BuildError: The log cannot be read from the device
    """
    root = root or Path.cwd()
    if flavor not in FLAVORS:
        raise ValidationError(f"Unknown flavor: {flavor} (use dev, qa or uat)")
    if platform not in ("android", "ios"):
        raise ValidationError(f"Unknown platform: {platform} (use android or ios)")

    app_id = _app_id(flavor)
    out = root / "logs" / "api_log.txt"
    out.parent.mkdir(parents=True, exist_ok=True)

    try:
        if platform == "android":
            probe = subprocess.run(
                ["adb", "shell", "run-as", app_id, "ls", "app_flutter/api_log.txt"],
                capture_output=True,
            )
            if probe.returncode != 0:
                raise BuildError(
                    f"No api_log.txt for {app_id}. Is a debug {flavor} build installed, "
                    "restarted with this code, and has it made an API call?"
                )
            data = subprocess.run(
                ["adb", "exec-out", "run-as", app_id, "cat", "app_flutter/api_log.txt"],
                capture_output=True,
                check=True,
            ).stdout
            out.write_bytes(data)
            if clear:
                subprocess.run(
                    ["adb", "shell", "run-as", app_id, "sh", "-c", "': > app_flutter/api_log.txt'"],
                    check=True,
                )
        else:
            container = subprocess.run(
                ["xcrun", "simctl", "get_app_container", "booted", app_id, "data"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            source = Path(container) / "Documents" / "api_log.txt"
            shutil.copy(source, out)
            if clear:
                source.write_text("")
    except FileNotFoundError as e:
        raise BuildError(f"{'adb' if platform == 'android' else 'xcrun'} not found.") from e
    except (subprocess.CalledProcessError, OSError) as e:
        raise BuildError(f"Failed to read the log from the {platform} device: {e}") from e

    lines = len(out.read_text().splitlines())
    console.print(f"[green]✓[/green] Saved {lines} lines to {out.relative_to(root)}")
    apis = root / "logs" / "apis"
    count = split_api_log(out, apis)
    console.print(f"[green]✓[/green] Split into {count} API files in {apis.relative_to(root)}")
    return out
