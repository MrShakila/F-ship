"""Fast iOS pre-flight checks. Catches signing/config errors before a slow archive."""

import os
import plistlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from rich.console import Console

console = Console()


def _ok(msg: str) -> None:
    console.print(f"[green]✓[/green] {msg}")


def _warn(msg: str) -> None:
    console.print(f"[yellow]⚠[/yellow] {msg}")


def _fail(msg: str) -> None:
    console.print(f"[red]✗ {msg}[/red]")


def _find_scheme(ios: Path, flavor: str) -> Path | None:
    schemes = ios / "Runner.xcodeproj" / "xcshareddata" / "xcschemes"
    if not schemes.is_dir():
        return None
    for f in schemes.glob("*.xcscheme"):
        if f.stem.lower() == flavor.lower():
            return f
    return None


def _archive_config(scheme: Path) -> str | None:
    try:
        node = ET.parse(scheme).getroot().find("ArchiveAction")
        return node.get("buildConfiguration") if node is not None else None
    except ET.ParseError:
        return None


def _build_settings(ios: Path, scheme: str, config: str | None) -> dict[str, str]:
    # -project (not -workspace): skips Pods and package resolution, which can hang
    cmd = [
        "xcodebuild", "-showBuildSettings", "-project", "Runner.xcodeproj",
        "-scheme", scheme, "-disableAutomaticPackageResolution", "-skipPackageUpdates",
    ]
    if config:
        cmd += ["-configuration", config]
    try:
        result = subprocess.run(
            cmd, cwd=ios, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL
        )
    except subprocess.TimeoutExpired:
        _fail("xcodebuild timed out after 30s reading build settings (open Xcode once, accept any license or prompt)")
        return {}
    if result.returncode != 0:
        return {}
    settings = {}
    for line in result.stdout.splitlines():
        m = re.match(r"\s+(\w+) = (.*)$", line)
        if m:
            settings[m.group(1)] = m.group(2)
    return settings


def _find_google_plist(ios: Path, flavor: str) -> Path | None:
    for p in ios.rglob("GoogleService-Info.plist"):
        if "Pods" in p.parts or "build" in p.parts:
            continue
        if flavor.lower() in [part.lower() for part in p.relative_to(ios).parts[:-1]]:
            return p
    return None


def check_ios(flavor: str, flavor_config, project: Path | None = None) -> bool:
    """Print iOS checks for a flavor. Returns False if any blocking problem was found."""
    root = project or Path.cwd()
    ios = root / "ios"
    ok = True
    console.print("\n[bold]iOS checks[/bold]")

    if sys.platform != "darwin":
        _fail("iOS builds need macOS")
        return False
    if not ios.is_dir() or not (ios / "Runner.xcworkspace").exists():
        _fail("ios/Runner.xcworkspace not found")
        return False
    if subprocess.run(["xcodebuild", "-version"], capture_output=True).returncode != 0:
        _fail("xcodebuild not available (install Xcode, run xcode-select)")
        return False

    if not flavor_config.ipa_path:
        _fail("ipa_path not set for this flavor in .config/fship.json")
        ok = False
    if not os.getenv(flavor_config.firebase_app_id_env_ios or ""):
        _fail(f"{flavor_config.firebase_app_id_env_ios} not set in .env.{flavor}")
        ok = False

    if not (ios / "Pods").is_dir() or not (ios / "Podfile.lock").exists():
        _fail("CocoaPods not installed. Run: cd ios && pod install")
        ok = False
    else:
        _ok("Pods installed")

    scheme_file = _find_scheme(ios, flavor)
    if not scheme_file:
        _fail(f"No shared Xcode scheme named '{flavor}' (flutter build ipa --flavor {flavor} needs it)")
        return False
    _ok(f"Scheme: {scheme_file.stem}")

    config = _archive_config(scheme_file)
    console.print("[dim]Reading build settings...[/dim]")
    settings = _build_settings(ios, scheme_file.stem, config)
    if not settings:
        _fail(f"xcodebuild could not read build settings (scheme {scheme_file.stem}, configuration {config})")
        return False
    _ok(f"Archive configuration: {config}")

    bundle_id = settings.get("PRODUCT_BUNDLE_IDENTIFIER", "")
    team = settings.get("DEVELOPMENT_TEAM", "")
    style = settings.get("CODE_SIGN_STYLE", "")
    if bundle_id:
        _ok(f"Bundle ID: {bundle_id}")
    else:
        _fail("PRODUCT_BUNDLE_IDENTIFIER missing")
        ok = False
    if team:
        _ok(f"Team: {team} ({style or 'signing style unset'})")
    else:
        _fail("DEVELOPMENT_TEAM not set for this configuration")
        ok = False

    try:
        ids = subprocess.run(
            ["security", "find-identity", "-v", "-p", "codesigning"],
            capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL,
        ).stdout
    except subprocess.TimeoutExpired:
        _fail("Keychain lookup timed out (unlock the keychain)")
        return False
    if "0 valid identities" in ids or "valid identities found" not in ids:
        _fail("No valid code signing identity in the keychain")
        ok = False
    else:
        _ok("Code signing identity present")
        if team and f"({team})" not in ids:
            _warn(f"No signing identity for team {team}; Xcode managed signing may still fetch one")

    if style == "Manual":
        profile = settings.get("PROVISIONING_PROFILE_SPECIFIER", "")
        if profile:
            _ok(f"Provisioning profile: {profile}")
        else:
            _fail("Manual signing but PROVISIONING_PROFILE_SPECIFIER is empty")
            ok = False

    plist = _find_google_plist(ios, flavor)
    if not plist:
        _warn(f"No {flavor} GoogleService-Info.plist found under ios/")
    else:
        try:
            data = plistlib.loads(plist.read_bytes())
            if bundle_id and data.get("BUNDLE_ID") != bundle_id:
                _fail(f"{plist.relative_to(root)}: BUNDLE_ID {data.get('BUNDLE_ID')} != {bundle_id}")
                ok = False
            else:
                _ok(f"GoogleService-Info.plist bundle matches ({plist.relative_to(root)})")
            env_id = os.getenv(flavor_config.firebase_app_id_env_ios or "")
            if env_id and data.get("GOOGLE_APP_ID") != env_id:
                _fail(f"GOOGLE_APP_ID in plist differs from {flavor_config.firebase_app_id_env_ios} in .env.{flavor}")
                ok = False
        except Exception as e:
            _fail(f"Cannot read {plist}: {e}")
            ok = False

    return ok
