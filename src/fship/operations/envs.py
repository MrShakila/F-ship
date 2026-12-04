"""Env class generation (.env.example -> Dart) and Firebase key extraction."""

import re
from pathlib import Path
from rich.console import Console

from fship.errors import ValidationError

console = Console()

ENV_DIR = "lib/infrastructure/config/env"

# (class name, .env file, folder, dart file, Flavor enum value)
ENVS = [
    ("DevEnv", ".env.dev", "env.dev", "env.dev.dart", "Flavor.dev"),
    ("ProdEnv", ".env.prod", "env.prod", "env.prod.dart", "Flavor.prod"),
    ("QaEnv", ".env.qa", "env.qa", "env.qa.dart", "Flavor.qa"),
    ("UatEnv", ".env.uat", "env.uat", "env.uat.dart", "Flavor.uat"),
]

PLATFORMS = ["web", "android", "ios", "macos", "windows"]


def dart_var_name(key: str) -> str:
    """Map an ALL_CAPS .env key to a Dart variable name."""
    if key == "DEVTOKENA":
        return "devTokenA"
    if key == "DEVTOKENI":
        return "devTokenI"
    return key.lower()


def read_env_keys(example: Path) -> list[str]:
    keys = []
    for line in example.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            keys.append(line.split("=")[0].strip())
    return keys


def generate_envs(root: Path, package: str) -> list[Path]:
    """Generate one Envied class per environment plus the master env.dart.

    Raises:
        ValidationError: If .env.example is missing
    """
    example = root / ".env.example"
    if not example.exists():
        raise ValidationError(".env.example not found. Please create it at the root of the project.")

    keys = read_env_keys(example)
    written = []

    for name, env_path, folder, filename, _flavor in ENVS:
        lines = [
            "import 'package:envied/envied.dart';",
            "",
            f"part '{filename.replace('.dart', '.g.dart', 1)}';",
            "",
            f"@Envied(name: '{name}', path: '{env_path}', requireEnvFile: true)",
            f"abstract class {name} {{",
        ]
        for i, key in enumerate(keys):
            var = dart_var_name(key)
            lines.append(f"  @EnviedField(varName: '{key}', obfuscate: true)")
            lines.append(f"  static String {var} = _{name}.{var};")
            if i < len(keys) - 1:
                lines.append("")
        lines.append("}")

        out = root / ENV_DIR / folder / filename
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n")
        console.print(f"Generated {out.relative_to(root)}")
        written.append(out)

    master = [
        "// Master env.dart file generated dynamically",
        "",
        f"import 'package:{package}/infrastructure/config/app.dart';",
        f"import 'package:{package}/domain/enums/flavor.dart';",
    ]
    master += [f"import '{folder}/{filename}';" for _n, _p, folder, filename, _f in ENVS]
    master += ["", "class Env {"]
    for i, key in enumerate(keys):
        var = dart_var_name(key)
        master.append(f"  static String get {var} {{")
        master.append("    switch (App.config.flavor) {")
        for name, _p, _fo, _fi, flavor in ENVS:
            master.append(f"      case {flavor}:")
            master.append(f"        return {name}.{var};")
        master.append("    }")
        master.append("  }")
        if i < len(keys) - 1:
            master.append("")
    master.append("}")

    out = root / ENV_DIR / "env.dart"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(master) + "\n")
    console.print(f"Generated {out.relative_to(root)}")
    written.append(out)
    return written


def parse_firebase_options(content: str) -> dict[str, str]:
    """Read FirebaseOptions blocks and return {KEYPLATFORM: value}."""
    updates: dict[str, str] = {}
    for platform in PLATFORMS:
        block = re.search(
            rf"static (const )?FirebaseOptions {platform} = FirebaseOptions\((.*?)\);",
            content,
            re.DOTALL,
        )
        if not block:
            continue
        for key, val in re.findall(r"(\w+):\s*['\"]([^'\"]+)['\"]", block.group(2)):
            updates[f"{key.upper()}{platform.upper()}"] = val
    return updates


def extract_firebase_env(source: Path, targets: list[Path]) -> bool:
    """Write Firebase keys from a generated options file into .env files.

    Raises:
        ValidationError: If the source file does not exist
    """
    if not source.exists():
        raise ValidationError(f"source file {source} does not exist.")

    updates = parse_firebase_options(source.read_text())
    if not updates:
        console.print(f"No configuration values found in {source}.")
        return False

    for target in targets:
        content = target.read_text() if target.exists() else ""
        for key, val in updates.items():
            pattern = re.compile(rf"^{key}=.*", re.MULTILINE)
            line = f'{key}="{val}"'
            if pattern.search(content):
                content = pattern.sub(lambda _m, line=line: line, content)
            else:
                content += f"\n{line}"
        target.write_text(content.strip() + "\n")
        console.print(f"[green]✓[/green] Automatically updated {target}")
    return True
