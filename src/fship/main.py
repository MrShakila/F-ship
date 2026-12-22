import typer
import os
import subprocess
import sys
from pathlib import Path
from rich.console import Console

from fship.core import load_config, get_flavor
from fship.core.config import CONFIG_FILE, CONFIG_DIR, DEFAULT_CFG, save_config
from fship.runner import run_release, run_publish
from fship.errors import FshipError, ValidationError
from fship.validation import validate_bump_part

app = typer.Typer(
    help="fship — Flutter Ship. Orchestrate release workflows to Firebase App Distribution.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def release(
    flavor: str = typer.Argument(
        None, help="Flavor to release (qa, uat, prod, or custom). Prompted if omitted."
    ),
    version: str = typer.Option(
        None,
        "--version",
        "-v",
        help="Exact version to release (e.g. 1.2.4+46). Interactive if omitted.",
    ),
    bump: str = typer.Option(
        None,
        "--bump",
        "-b",
        help="Auto-increment version: patch, minor, or major. Resets build to 0.",
    ),
    skip_build: bool = typer.Option(
        False, "--skip-build", help="Skip Flutter build step (for testing)"
    ),
    skip_distribute: bool = typer.Option(
        False,
        "--skip-distribute",
        help="Skip Firebase distribution (for dry-run)",
    ),
    no_push: bool = typer.Option(
        False, "--no-push", help="Commit and tag but do not push to remote"
    ),
    resume_from: str = typer.Option(
        None,
        "--resume-from",
        help="Resume from step: version, changelog, tag, build, distribute (skips earlier steps)",
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y", help="Skip the confirmation prompt"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Show version and steps only; change nothing"
    ),
    platform: str = typer.Option(
        None,
        "--platform",
        "-p",
        help="android, ios or both. Prompted when interactive if omitted.",
    ),
):
    """Release a flavor to Firebase App Distribution.

    Examples:
        fship ship qa                    # Interactive version prompt
        fship ship qa --version 1.2.4+46  # Exact version
        fship ship qa --bump patch       # Auto-bump patch version
        fship ship qa --resume-from build   # Skip version/tag, retry from build
        fship ship qa --resume-from distribute  # Skip build, retry distribution
    """
    try:
        if not flavor:
            from rich.prompt import Prompt
            names = list(load_config(load_env=False).flavors.keys())
            for i, name in enumerate(names, 1):
                console.print(f"  [green]{i})[/green] {name}")
            pick = Prompt.ask("Flavor (number or name)", default="1")
            flavor = names[int(pick) - 1] if pick.isdigit() and 1 <= int(pick) <= len(names) else pick
        config = load_config(flavor)
        flavor_config = get_flavor(config, flavor)

        if bump:
            validate_bump_part(bump)
        if version and bump:
            raise ValidationError("Cannot specify both --version and --bump")
        if resume_from and resume_from not in ["version", "changelog", "notes", "tag", "build", "distribute"]:
            raise ValidationError(f"Invalid resume step: {resume_from}")
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    if platform and platform.lower() not in ("android", "ios", "both"):
        console.print("[red]Error: --platform must be android, ios or both[/red]")
        raise typer.Exit(1)
    if not platform:
        if sys.stdin.isatty() and not skip_build and not dry_run:
            from rich.prompt import Prompt
            platform = Prompt.ask(
                "Platform", choices=["android", "ios", "both"], default="both"
            )
        else:
            platform = "both"
    platform = platform.lower()

    parallel = os.getenv("FSHIP_PARALLEL_BUILDS", "").lower() in ("1", "true")

    success = run_release(
        flavor,
        flavor_config,
        version=version,
        bump=bump,
        skip_build=skip_build,
        skip_distribute=skip_distribute,
        no_push=no_push,
        resume_from=resume_from,
        parallel_builds=parallel,
        known_flavors=set(config.flavors.keys()),
        assume_yes=yes or not sys.stdin.isatty(),
        platform=platform,
        dry_run=dry_run,
    )

    raise typer.Exit(0 if success else 1)


_PASSTHROUGH = {
    "context_settings": {
        "allow_extra_args": True,
        "ignore_unknown_options": True,
        "help_option_names": [],
    }
}


def _run_getx(subcommand: str, args: list[str]) -> None:
    from fship.operations.getx import run_get

    try:
        code = run_get([subcommand, *args])
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    raise typer.Exit(code)


@app.command("create", **_PASSTHROUGH)
def create(ctx: typer.Context):
    """Clean architecture scaffolding. Usage: fship create <kind> <name> [--force] [--no-route].

    Kinds: feature (all layers), view, controller, binding, usecase, repository, model.
    Output goes to lib/features/<name>/{data,domain,presentation}.
    Widgets: fship create widget <name> (lib/core/widgets) or fship create widget <name> on <feature>.
    Forms: fship create form <name> <field[:type]>... [on <feature>] (reactive_forms, types: string email password int double bool).
    Anything else (e.g. page:home, screen:home) is passed to GetX CLI.
    """
    from fship.operations.clean_arch import (
        FEATURES_DIR,
        KINDS,
        create_clean,
        read_package_name,
        register_route,
        route_hint,
    )

    args = list(ctx.args)
    force = "--force" in args
    no_route = "--no-route" in args
    args = [a for a in args if a not in ("--force", "--no-route")]

    if args and args[0] == "widget":
        from fship.operations.clean_arch import create_widget

        if len(args) == 2:
            _guard(create_widget, args[1], None, force)
        elif len(args) == 4 and args[2] == "on":
            _guard(create_widget, args[1], args[3], force)
        else:
            console.print("[red]Usage: fship create widget <name> \\[on <feature>] \\[--force][/red]")
            raise typer.Exit(1)
        return

    if args and args[0] == "form":
        from fship.operations.forms import TYPES, create_form

        rest = args[1:]
        feature = None
        if len(rest) >= 3 and rest[-2] == "on":
            feature, rest = rest[-1], rest[:-2]
        if not rest:
            console.print("[red]Usage: fship create form <name> <field[:type]>... \\[on <feature>] \\[--force][/red]")
            console.print(f"[dim]Types: {', '.join(TYPES)} (default string). Example: fship create form login email:email password:password[/dim]")
            raise typer.Exit(1)
        _guard(create_form, rest[0], rest[1:], feature, force)
        return

    if len(args) != 2 or args[0] not in KINDS:
        _run_getx("create", args)  # exits

    kind, name = args
    try:
        written = create_clean(kind, name, force=force)
        if kind in ("feature", "view", "binding") and written:
            root = Path.cwd()
            base = root / FEATURES_DIR / name / "presentation"
            ready = (base / "views" / f"{name}_view.dart").exists() and (base / "bindings" / f"{name}_binding.dart").exists()
            status = "skipped" if no_route or not ready else register_route(name, root)
            if status == "exists":
                console.print(f"[dim]Route /{name} is already registered.[/dim]")
            elif status != "added":
                reason = (
                    "" if no_route
                    else " (needs both the view and the binding)" if not ready
                    else " (no GetPage list found)"
                )
                console.print(f"\n[dim]Register the route{reason}:[/dim]")
                console.print(route_hint(name, read_package_name(root)))
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("generate", **_PASSTHROUGH)
def generate(ctx: typer.Context):
    """GetX CLI generators: fship generate locales assets/locales, fship generate model on x with y.json."""
    _run_getx("generate", list(ctx.args))


@app.command("sort", **_PASSTHROUGH)
def sort(ctx: typer.Context):
    """Sort imports and format Dart files (GetX CLI sort)."""
    _run_getx("sort", list(ctx.args))


def _require_project() -> Path:
    root = Path.cwd()
    if not (root / "pubspec.yaml").exists():
        console.print("[red]Error: pubspec.yaml not found. Run from the Flutter project root.[/red]")
        raise typer.Exit(1)
    return root


def _package_name(root: Path) -> str:
    from fship.operations.clean_arch import read_package_name

    return read_package_name(root)


def _app_id_summary(app_id: str) -> str:
    """Firebase app ids look like 1:<project number>:<platform>:<hash>; show what identifies the project."""
    parts = app_id.split(":")
    if len(parts) == 4:
        return f"project {parts[1]}, {parts[2]}, ...{parts[3][-6:]}"
    return "set (unrecognised format)"


def _guard(fn, *args, **kwargs):
    """Run fn, turning FshipError into a clean error exit."""
    try:
        return fn(*args, **kwargs)
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("api")
def api_cmd():
    """Scaffold a new API endpoint: model, provider, client, interface, cancel token (interactive)."""
    from rich.prompt import Prompt
    from fship.operations.api_scaffold import create_api

    root = _require_project()
    console.rule("[bold]Auto API Creator[/bold]")
    method = Prompt.ask("Method name (e.g. getUserDetails)").strip()
    http = Prompt.ask("HTTP method", choices=["get", "post", "put", "delete"], default="get")
    url = Prompt.ask("Endpoint URL (e.g. /api/user)").strip()
    model = Prompt.ask("Return model (e.g. BaseModel, AppUserModel)").strip()
    if not (method and url and model):
        console.print("[red]Method name, URL and return model are required.[/red]")
        raise typer.Exit(1)
    if not (method.isidentifier() and model.isidentifier()):
        console.print("[red]Method name and model must be valid Dart identifiers.[/red]")
        raise typer.Exit(1)
    _guard(create_api, method, http, url, model, _package_name(root), root)
    console.print("[dim]Run `fship fix` if you need generated files.[/dim]")


@app.command("envs")
def envs_cmd():
    """Generate Dart env classes (dev, qa, uat, prod) from .env.example."""
    from fship.operations.envs import generate_envs

    root = _require_project()
    _guard(generate_envs, root, _package_name(root))


@app.command("firebase")
def firebase_cmd():
    """Run flutterfire for sandbox (dev, qa, uat) and live (prod), then write keys into .env files."""
    from fship.operations.firebase import bind_firebase

    _guard(bind_firebase, _require_project())


@app.command("firebase-env")
def firebase_env_cmd(
    source: str = typer.Argument(..., help="Generated firebase options .dart file"),
    targets: list[str] = typer.Argument(..., help=".env file(s) to update"),
):
    """Extract Firebase keys from an options file into .env files."""
    from fship.operations.envs import extract_firebase_env

    _guard(extract_firebase_env, Path(source), [Path(t) for t in targets])


@app.command("app-name")
def app_name_cmd(name: str = typer.Argument(..., help="App display name")):
    """Update Android flavor app names (build.gradle and manifest label)."""
    from fship.operations.appname import update_flavor_names

    _guard(update_flavor_names, name, _require_project())


@app.command("rename")
def rename_cmd():
    """Change app display name, bundle ID and Dart package name across platforms (interactive)."""
    from fship.operations.appname import rename_project

    _guard(rename_project, _require_project())


@app.command("splash")
def splash_cmd():
    """Build assets/images/app_icon_splash.png from app_icon.png (needs Pillow)."""
    from fship.operations.assets import create_splash_icon

    _guard(create_splash_icon, _require_project())


@app.command("api-log")
def api_log_cmd(
    flavor: str = typer.Argument("dev", help="dev, qa or uat"),
    platform: str = typer.Argument("android", help="android or ios"),
    clear: bool = typer.Option(False, "--clear", help="Empty the log on the device after copying"),
):
    """Pull api_log.txt from a device or simulator into logs/ and split it per API."""
    from fship.operations.apilog import pull_api_log

    _guard(pull_api_log, flavor, platform, clear, _require_project())


@app.command("fix")
def fix_cmd(
    watch: bool = typer.Option(False, "--watch", "-w", help="Run build_runner in watch mode only"),
):
    """Code generation: build_runner, then dart fix --apply."""
    from fship.operations.builder import run_build_runner

    _require_project()
    _guard(run_build_runner, watch=watch)
    if watch:
        return
    console.print("\n[bold blue]→[/bold blue] dart fix --apply")
    try:
        code = subprocess.run(["dart", "fix", "--apply"], check=False).returncode
    except FileNotFoundError:
        console.print("[red]Error: Dart not found. Install Flutter SDK or add to PATH.[/red]")
        raise typer.Exit(1)
    raise typer.Exit(code)


@app.command("flavors")
def flavors_cmd(
    names: str = typer.Argument(..., help="Comma-separated flavors, e.g. qa,uat,prod"),
):
    """Add flavors to the current Flutter project: lib/main_<flavor>.dart, Android productFlavors, .config/fship.json."""
    from fship.operations.project import parse_flavors, setup_flavors

    if not Path("pubspec.yaml").exists():
        console.print("[red]Error: pubspec.yaml not found. Run from the Flutter project root.[/red]")
        raise typer.Exit(1)
    try:
        setup_flavors(Path.cwd(), parse_flavors(names))
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("gen")
def gen(
    watch: bool = typer.Option(
        False, "--watch", "-w", help="Keep running and regenerate on file changes"
    ),
    no_delete: bool = typer.Option(
        False, "--no-delete", help="Do not pass --delete-conflicting-outputs"
    ),
):
    """Run Dart code generation only (dart run build_runner build)."""
    from fship.operations.builder import run_build_runner

    try:
        run_build_runner(watch=watch, delete_conflicting=not no_delete)
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def status(
    flavor: str = typer.Argument(None, help="Flavor to check (optional)"),
):
    """Show current version, last release, and pending commits."""
    try:
        from fship.core.versioning import read_version
        current = read_version()
        console.print(f"[bold]Current version:[/bold] [cyan]{current}[/cyan]")
    except Exception as e:
        console.print(f"[yellow]Version: unknown ({e})[/yellow]")

    try:
        result = subprocess.run(
            ["git", "tag", "--sort=-version:refname"],
            capture_output=True, text=True, check=False,
        )
        tags = [t.strip() for t in result.stdout.strip().split("\n") if t.strip()]
        if flavor:
            tags = [t for t in tags if flavor in t or t.startswith("v") and "-" not in t]
        last_tag = tags[0] if tags else None

        if last_tag:
            console.print(f"[bold]Last release:[/bold] [green]{last_tag}[/green]")
            date_result = subprocess.run(
                ["git", "log", "-1", "--format=%ar", last_tag],
                capture_output=True, text=True, check=False,
            )
            if date_result.returncode == 0:
                console.print(f"[bold]Released:[/bold] {date_result.stdout.strip()}")

            count_result = subprocess.run(
                ["git", "rev-list", "--count", f"{last_tag}..HEAD"],
                capture_output=True, text=True, check=False,
            )
            if count_result.returncode == 0:
                count = count_result.stdout.strip()
                console.print(f"[bold]Pending commits:[/bold] {count}")
        else:
            console.print("[dim]No releases found.[/dim]")
    except Exception as e:
        console.print(f"[yellow]Git info unavailable: {e}[/yellow]")


@app.command("pre-check")
def pre_check(
    flavor: str = typer.Argument(..., help="Flavor to validate"),
    ios_flag: bool = typer.Option(
        False, "--ios", help="Also check iOS: scheme, signing, bundle id, GoogleService-Info.plist"
    ),
):
    """Run pre-release checks: Flutter, Firebase credentials, config."""
    console.rule(f"[bold cyan]Pre-release checks for {flavor}[/bold cyan]")
    all_ok = True

    try:
        config = load_config(flavor)
        flavor_config = get_flavor(config, flavor)
        console.print(f"[green]✓[/green] Config: flavor '{flavor}' found")
    except FshipError as e:
        console.print(f"[red]✗ Config: {e}[/red]")
        raise typer.Exit(1)

    result = subprocess.run(["flutter", "--version"], capture_output=True, text=True)
    if result.returncode == 0:
        version_line = result.stdout.split("\n")[0]
        console.print(f"[green]✓[/green] Flutter: {version_line}")
    else:
        console.print("[red]✗ Flutter not found[/red]")
        all_ok = False

    result = subprocess.run(["firebase", "--version"], capture_output=True, text=True)
    if result.returncode == 0:
        console.print(f"[green]✓[/green] Firebase CLI: {result.stdout.strip()}")
    else:
        console.print("[red]✗ Firebase CLI not found (npm install -g firebase-tools)[/red]")
        all_ok = False

    android_id = os.getenv(flavor_config.firebase_app_id_env_android)
    ios_id = os.getenv(flavor_config.firebase_app_id_env_ios)
    if android_id:
        console.print(f"[green]✓[/green] APPIDANDROID: {_app_id_summary(android_id)}")
    else:
        console.print(f"[red]✗ APPIDANDROID not set in .env.{flavor}[/red]")
        all_ok = False
    if ios_id:
        console.print(f"[green]✓[/green] APPIDIOS: {_app_id_summary(ios_id)}")
    else:
        console.print(f"[yellow]⚠[/yellow] APPIDIOS not set (iOS distribution will be skipped)")

    if ios_flag:
        from fship.operations.ios_check import check_ios
        if not check_ios(flavor, flavor_config):
            all_ok = False

    from pathlib import Path as _Path
    apk = _Path(flavor_config.apk_path)
    if apk.exists():
        console.print(f"[green]✓[/green] APK exists: {apk}")
    else:
        console.print(f"[yellow]⚠[/yellow] APK not built yet: {apk}")

    console.print()
    if all_ok:
        console.print("[bold green]✓ All checks passed. Ready to release.[/bold green]")
    else:
        console.print("[bold red]✗ Issues found. Fix before releasing.[/bold red]")
    raise typer.Exit(0 if all_ok else 1)


@app.command("multi-release")
def multi_release(
    flavors: str = typer.Argument(..., help="Comma-separated flavors (e.g., qa,uat)"),
    bump: str = typer.Option(None, "--bump", "-b", help="Auto-bump: patch, minor, or major"),
    skip_build: bool = typer.Option(False, "--skip-build"),
    skip_distribute: bool = typer.Option(False, "--skip-distribute"),
    no_push: bool = typer.Option(False, "--no-push"),
):
    """Release multiple flavors in sequence.

    Example:
        fship multi qa,uat --bump patch
    """
    from fship.runner import run_multi_release

    flavor_list = [f.strip() for f in flavors.split(",") if f.strip()]
    if not flavor_list:
        console.print("[red]No flavors specified.[/red]")
        raise typer.Exit(1)

    try:
        config = load_config()  # load config only (env loaded per-flavor in run_multi_release)
        if bump:
            validate_bump_part(bump)
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    results = run_multi_release(
        flavor_list, config,
        bump=bump,
        skip_build=skip_build,
        skip_distribute=skip_distribute,
        no_push=no_push,
    )

    all_ok = all(results.values())
    raise typer.Exit(0 if all_ok else 1)


@app.command()
def publish(
    version: str = typer.Option(
        None,
        "--version",
        "-v",
        help="Exact version (e.g. 1.2.3+0). Interactive if omitted.",
    ),
    bump: str = typer.Option(
        None,
        "--bump",
        "-b",
        help="Auto-bump: patch, minor, or major.",
    ),
    no_push: bool = typer.Option(
        False, "--no-push", help="Commit and tag locally only, skip push"
    ),
):
    """Prepare package for publishing: version bump, changelog, commit, tag, and push.

    No build or Firebase distribution. Use before dart pub publish.

    Examples:
        fship publish --bump patch         # Auto-bump patch, commit, tag, push
        fship publish --version 1.2.3+0   # Exact version
        fship publish --no-push            # Commit + tag locally, no push
    """
    try:
        if bump:
            validate_bump_part(bump)
        if version and bump:
            raise ValidationError("Cannot specify both --version and --bump")
    except FshipError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    success = run_publish(version=version, bump=bump, no_push=no_push)
    raise typer.Exit(0 if success else 1)


def _extra_setup(root: Path) -> None:
    """Offer the optional project setup commands (env, sync, splash, title). Each defaults to no."""
    from rich.prompt import Confirm, Prompt

    console.print("\n[bold]Extra setup[/bold] [dim](each step is optional)[/dim]")

    def run(label: str, fn, *args) -> None:
        try:
            fn(*args)
        except FshipError as e:
            console.print(f"[yellow]⚠ {label} skipped: {e}[/yellow]")

    if (root / ".env.example").exists() and Confirm.ask("Generate Dart env classes from .env.example? (fship env)", default=False):
        from fship.operations.envs import generate_envs

        run("env", lambda: generate_envs(root, _package_name(root)))

    if Confirm.ask("Bind Firebase for dev/qa/uat/prod and fill .env files? (fship sync)", default=False):
        from fship.operations.firebase import bind_firebase

        run("sync", bind_firebase, root)

    if (root / "assets" / "images" / "app_icon.png").exists() and Confirm.ask(
        "Create the Android 12 splash icon? (fship splash)", default=False
    ):
        from fship.operations.assets import create_splash_icon

        run("splash", create_splash_icon, root)

    if (root / "android" / "app" / "build.gradle").exists() and Confirm.ask(
        "Set the Android flavor app names? (fship title)", default=False
    ):
        from fship.operations.appname import update_flavor_names

        run("title", update_flavor_names, Prompt.ask("App display name"), root)


@app.command()
def init(
    interactive: bool = typer.Option(True, "--interactive/--no-interactive", help="Interactive setup with Firebase app ID guide"),
    name: str = typer.Option(None, "--name", help="New project name (snake_case); only used outside a Flutter project"),
    org: str = typer.Option(None, "--org", help="New project organization, e.g. com.example"),
    flavors: str = typer.Option(None, "--flavors", help="New project flavors, comma-separated (prompted if omitted)"),
):
    """Initialize fship. In a Flutter project: config and Firebase setup. Elsewhere: create a new GetX clean architecture project."""
    from rich.prompt import Prompt

    if not Path("pubspec.yaml").exists():
        from fship.operations.project import create_project

        console.rule("[bold cyan]fship New Project[/bold cyan]")
        console.print("[dim]No pubspec.yaml here, creating a new Flutter project (GetX + clean architecture).[/dim]\n")
        name = name or Prompt.ask("Project name (snake_case)")
        org = org or Prompt.ask("Organization", default="com.example")
        flavors_raw = flavors if flavors is not None else Prompt.ask(
            "Flavors (comma-separated, empty for none)", default="qa,uat,prod"
        )
        try:
            from fship.operations.project import parse_flavors, setup_flavors

            flavor_list = parse_flavors(flavors_raw) if flavors_raw.strip() else []
            project = create_project(name, org)
            if flavor_list:
                console.print("\n[bold blue]→[/bold blue] Flavors")
                setup_flavors(project, flavor_list)
        except FshipError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)
        if sys.stdin.isatty():
            _extra_setup(project)
        console.print(f"\n[bold green]✓ Project created:[/bold green] {project}")
        if flavor_list:
            console.print(f"[dim]Next:[/dim] cd {project.name}, add .env.<flavor> with APPIDANDROID and APPIDIOS, then [cyan]fship release <flavor>[/cyan]")
        else:
            console.print(f"[dim]Next:[/dim] cd {project.name} && fship init   [dim]# configure flavors and Firebase[/dim]")
        return

    CONFIG_DIR.mkdir(exist_ok=True)

    if CONFIG_FILE.exists():
        console.print(f"[dim]{CONFIG_FILE} already exists.[/dim]")
        overwrite = Prompt.ask("[yellow]Overwrite?[/yellow]", choices=["y", "n"], default="n")
        if overwrite != "y":
            return

    console.rule("[bold cyan]fship Setup[/bold cyan]")
    console.print()

    config = DEFAULT_CFG.copy()
    config["flavors"] = {}

    if interactive:
        console.print("[bold]Step 1: Configure Flavors[/bold]")
        console.print("[dim]Add flavors (qa, uat, prod, or custom)[/dim]\n")

        flavors = Prompt.ask(
            "Flavors (comma-separated)",
            default="qa,uat,prod"
        )

        for flavor in [f.strip() for f in flavors.split(",") if f.strip()]:
            console.print(f"\n[bold blue]→ {flavor.upper()}[/bold blue]")

            entrypoint = Prompt.ask(
                "  Dart entrypoint path",
                default=f"lib/main_{flavor}.dart"
            )

            apk_path = Prompt.ask(
                "  APK output path",
                default=f"build/app/outputs/flutter-apk/app-{flavor}-release.apk"
            )

            ipa_path = Prompt.ask(
                "  IPA output path (iOS)",
                default=f"build/ios/ipa/fship-{flavor}-release.ipa"
            )

            groups = Prompt.ask(
                "  Firebase distribution groups",
                default="testers"
            )

            config["flavors"][flavor] = {
                "firebase_app_id_env_android": "APPIDANDROID",
                "firebase_app_id_env_ios": "APPIDIOS",
                "entrypoint": entrypoint,
                "apk_path": apk_path,
                "ipa_path": ipa_path,
                "groups": groups,
            }

        console.print("\n[bold]Step 2: Get Firebase App IDs[/bold]")
        console.print()
        _print_firebase_setup_guide(config)

        console.print("\n[bold]Step 3: Set Environment Variables[/bold]")
        _print_env_setup(config)

    else:
        config = DEFAULT_CFG

    save_config(config)
    console.print(f"\n[green]✓[/green] Config saved to {CONFIG_FILE}")

    if interactive and config["flavors"]:
        from rich.prompt import Confirm

        if Confirm.ask("Generate lib/main_<flavor>.dart entrypoints and Android productFlavors?", default=False):
            from fship.operations.project import setup_flavors

            setup_flavors(Path.cwd(), list(config["flavors"]), write_config=False)

    if interactive:
        _extra_setup(Path.cwd())


def _print_firebase_setup_guide(config: dict) -> None:
    """Print guide for getting Firebase app IDs."""
    console.print("[yellow]Get your Firebase App IDs:[/yellow]\n")
    console.print("1. Go to [cyan]Firebase Console[/cyan]: https://console.firebase.google.com")
    console.print("2. Select your project")
    console.print("3. Click [bold]Project Settings[/bold] (gear icon)")
    console.print("4. Select [bold]Your apps[/bold] tab")
    console.print("5. Find your Android app and click it")
    console.print("6. Copy the [bold]Google App ID[/bold] (format: [dim]1:123456789:android:abcdef...[/dim])")
    console.print()
    console.print("[bold]App IDs needed for:[/bold]")
    for flavor, cfg in config.get("flavors", {}).items():
        android_key = cfg.get("firebase_app_id_env_android", "APPIDANDROID")
        ios_key = cfg.get("firebase_app_id_env_ios", "APPIDIOS")
        console.print(f"  {flavor:8} → {android_key} + {ios_key}")


def _print_env_setup(config: dict) -> None:
    """Print instructions for setting up environment variables."""
    console.print("[yellow]Option 1: Use .env.dev (single file for dev)[/yellow]\n")
    console.print("Create [bold].env.dev[/bold]:")
    console.print(f"  [cyan]APPIDANDROID[/cyan]=1:123456789:android:abcdef...")
    console.print(f"  [cyan]APPIDIOS[/cyan]=1:987654321:ios:fedcba...")
    console.print()

    console.print("[yellow]Option 2: Use flavor-specific files (recommended for CI/CD)[/yellow]\n")
    console.print("Flavor determined by filename (.env.{flavor}):\n")
    for flavor in config.get("flavors", {}).keys():
        console.print(f"Create [bold].env.{flavor}[/bold]:")
        console.print(f"  [cyan]APPIDANDROID[/cyan]=1:123456789:android:abcdef...")
        console.print(f"  [cyan]APPIDIOS[/cyan]=1:987654321:ios:fedcba...\n")

    console.print("[yellow]Option 3: Export as environment variables[/yellow]\n")
    console.print("In your shell:")
    console.print(f"  [dim]export APPIDANDROID='1:123456789:android:abcdef...'[/dim]")
    console.print(f"  [dim]export APPIDIOS='1:987654321:ios:fedcba...'[/dim]")
    console.print()

    console.print("[green]✓[/green] Run [cyan]fship validate[/cyan] after setup to verify")


@app.command()
def validate():
    """Validate config and required tools."""
    try:
        config = load_config()
        console.print(f"[green]✓[/green] Config loaded from {CONFIG_FILE}\n")

        console.print("[bold]Configured Flavors:[/bold]")
        for flavor, cfg in config.flavors.items():
            console.print(f"  [cyan]{flavor}:[/cyan] {cfg.entrypoint}")

            android_id = os.getenv(cfg.firebase_app_id_env_android)
            ios_id = os.getenv(cfg.firebase_app_id_env_ios)

            if android_id:
                console.print(f"    [green]✓[/green] {cfg.firebase_app_id_env_android} (Android)")
            else:
                console.print(f"    [yellow]⚠[/yellow] {cfg.firebase_app_id_env_android} not set")

            if ios_id:
                console.print(f"    [green]✓[/green] {cfg.firebase_app_id_env_ios} (iOS)")
            else:
                console.print(f"    [yellow]⚠[/yellow] {cfg.firebase_app_id_env_ios} not set")

    except Exception as e:
        console.print(f"[red]✗ Config validation failed: {e}[/red]")
        raise typer.Exit(1)

    tools = [
        ("flutter", "flutter --version"),
        ("firebase", "firebase --version"),
        ("git", "git --version"),
        ("git-chglog", "git-chglog --version"),
    ]

    console.print("\n[bold]Checking Tools:[/bold]")
    import subprocess

    for tool, cmd in tools:
        try:
            result = subprocess.run(
                cmd.split(),
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                console.print(f"[green]✓[/green] {tool}")
            else:
                console.print(f"[yellow]⚠[/yellow] {tool} (not working)")
        except FileNotFoundError:
            console.print(f"[red]✗[/red] {tool} (not found)")
        except Exception as e:
            console.print(f"[yellow]⚠[/yellow] {tool} ({e})")


@app.command()
def help():
    """Show detailed help with all commands and options."""
    from fship import __version__

    console.print(f"\n[bold cyan]fship {__version__}[/bold cyan] — Flutter Ship Release Orchestration")
    console.print("[dim]Automate Flutter releases to Firebase App Distribution[/dim]\n")

    console.print("[bold]COMMANDS[/bold]")
    console.print("  [cyan]ship[/cyan]            Release a flavor (version bump, build, distribute)")
    console.print("  [cyan]pub[/cyan]             Prepare package for pub.dev (version bump, changelog, commit & tag)")
    console.print("  [cyan]multi[/cyan]           Release multiple flavors in sequence")
    console.print("  [cyan]status[/cyan]          Show current version, last release, pending commits")
    console.print("  [cyan]check[/cyan]           Validate Flutter, Firebase, credentials before release")
    console.print("  [cyan]init[/cyan]            In a Flutter project: flavors and Firebase setup. Elsewhere: create a new project")
    console.print("  [cyan]flavor[/cyan]          Add flavors: lib/main_<flavor>.dart, Android productFlavors, fship.json")
    console.print("  [cyan]create[/cyan]          Clean architecture scaffold: create <feature|view|controller|binding|usecase|repository|model|widget|form> <name>")
    console.print("  [cyan]generate[/cyan]        GetX CLI generators (locales, model)")
    console.print("  [cyan]sort[/cyan]            Sort imports and format Dart files (GetX CLI)")
    console.print("  [cyan]api[/cyan]             Scaffold an API endpoint (model, provider, client)")
    console.print("  [cyan]env[/cyan]             Generate Dart env classes from .env.example")
    console.print("  [cyan]sync[/cyan]            flutterfire configure for all envs, write keys to .env files")
    console.print("  [cyan]keys[/cyan]            Extract Firebase keys: <options.dart> <.env files...>")
    console.print("  [cyan]fix[/cyan]             build_runner and dart fix --apply (--watch for build_runner watch mode)")
    console.print("  [cyan]rename[/cyan]          Change app name, bundle ID and Dart package name")
    console.print("  [cyan]title[/cyan]           Update Android flavor app names")
    console.print("  [cyan]splash[/cyan]          Generate the Android 12 splash icon")
    console.print("  [cyan]pull[/cyan]            Pull api_log.txt from a device or simulator")
    console.print("  [cyan]validate[/cyan]        Check tools, config, and environment")
    console.print("  [cyan]version[/cyan]         Show fship version")
    console.print("  [cyan]upgrade[/cyan]         Upgrade fship to the latest version")
    console.print("  [cyan]help[/cyan]            Show this help message\n")

    console.print("[bold]RELEASE OPTIONS[/bold]")
    console.print("  [cyan]fship ship <flavor> [OPTIONS][/cyan]\n")
    console.print("  [yellow]<flavor>[/yellow]                Required: qa, uat, prod, or custom")
    console.print("  [yellow]--version, -v VERSION[/yellow]   Exact version (e.g., 3.0.4+79)")
    console.print("  [yellow]--bump, -b PART[/yellow]         Auto-bump: patch, minor, or major")
    console.print("  [yellow]--skip-build[/yellow]            Skip Flutter build")
    console.print("  [yellow]--skip-distribute[/yellow]       Skip Firebase distribution")
    console.print("  [yellow]--no-push[/yellow]               Commit and tag locally, don't push")
    console.print("  [yellow]--resume-from STEP[/yellow]      Retry from step after failure")
    console.print("  [dim]                        Steps: version, changelog, notes, tag, build, distribute[/dim]\n")

    console.print("[bold]RELEASE EXAMPLES[/bold]")
    console.print("  [dim]# Interactive version selection[/dim]")
    console.print("  fship ship qa\n")
    console.print("  [dim]# Exact version[/dim]")
    console.print("  fship ship qa --version 3.0.4+79\n")
    console.print("  [dim]# Auto-bump patch[/dim]")
    console.print("  fship ship qa --bump patch\n")
    console.print("  [dim]# Dry run (version + tag only, no build)[/dim]")
    console.print("  fship ship qa --skip-build --skip-distribute\n")
    console.print("  [dim]# Retry distribution after fixing app ID[/dim]")
    console.print("  fship ship qa --resume-from distribute\n")
    console.print("  [dim]# Prod release (pure semantic X.Y.Z+0)[/dim]")
    console.print("  fship ship prod --bump patch\n")
    console.print("  [dim]# Parallel Android + iOS builds[/dim]")
    console.print("  FSHIP_PARALLEL_BUILDS=1 fship ship qa\n")

    console.print("[bold]PUBLISH (package, no build/distribute)[/bold]")
    console.print("  [cyan]fship pub [OPTIONS][/cyan]\n")
    console.print("  [yellow]--version, -v VERSION[/yellow]   Exact version (e.g., 1.2.3+0)")
    console.print("  [yellow]--bump, -b PART[/yellow]         Auto-bump: patch, minor, or major")
    console.print("  [yellow]--no-push[/yellow]               Commit and tag locally, don't push\n")
    console.print("[bold]PUBLISH EXAMPLES[/bold]")
    console.print("  [dim]# Auto-bump patch and prepare for pub.dev[/dim]")
    console.print("  fship pub --bump patch\n")
    console.print("  [dim]# Exact version[/dim]")
    console.print("  fship pub --version 1.2.3+0\n")
    console.print("  [dim]# Commit and tag locally only[/dim]")
    console.print("  fship pub --bump minor --no-push\n")

    console.print("[bold]PROJECT SETUP AND SCAFFOLDING[/bold]")
    console.print("  [dim]# New project: GetX + clean architecture + flavors[/dim]")
    console.print("  fship init --name my_app --org com.acme --flavors qa,uat,prod\n")
    console.print("  [dim]# Add flavors to an existing project[/dim]")
    console.print("  fship flavor qa,uat,prod\n")
    console.print("  [dim]# Clean architecture: lib/features/<name>/{data,domain,presentation}[/dim]")
    console.print("  fship create feature home")
    console.print("  fship create controller cart   [dim](--force overwrites)[/dim]")
    console.print("  fship create widget price_tag on cart   [dim](shared: fship create widget price_tag)[/dim]\n")
    console.print("  [dim]# Code generation and GetX CLI[/dim]")
    console.print("  fship fix --watch")
    console.print("  fship create page:login   fship generate locales assets/locales   fship sort lib\n")

    console.print("[bold]MULTI-RELEASE[/bold]")
    console.print("  [cyan]fship multi qa,uat --bump patch[/cyan]")
    console.print("  [dim]Releases qa then uat, shows per-flavor summary[/dim]\n")

    console.print("[bold]STATUS & CHECKS[/bold]")
    console.print("  [cyan]fship status qa[/cyan]        Current version, last tag, pending commits")
    console.print("  [cyan]fship pre-check qa[/cyan]     Flutter, Firebase CLI, credentials, APK path\n")

    console.print("[bold]VERSION FORMATS[/bold]")
    console.print("  [cyan]Prod:[/cyan]      X.Y.Z+0          (e.g., 3.0.5+0  — no suffix)")
    console.print("  [cyan]Non-prod:[/cyan]  X.Y.Z-suffix+B   (e.g., 3.0.4-qa-2+79)")
    console.print("             X.Y.Z+B          (auto-adds flavor suffix on bump)\n")

    console.print("[bold]AUTO-ROLLBACK[/bold]")
    console.print("  If distribution fails after commit/tag, fship reverts:")
    console.print("  • pubspec.yaml version")
    console.print("  • git commit (reset --soft)")
    console.print("  • git tag (deleted)")
    console.print("  Fix the issue and retry with [cyan]--resume-from distribute[/cyan]\n")

    console.print("[bold]ENVIRONMENT FILES[/bold]")
    console.print("  .env.qa / .env.uat / .env.prod   Per-flavor Firebase app IDs")
    console.print("  APPIDANDROID                      Firebase App ID for Android")
    console.print("  APPIDIOS                          Firebase App ID for iOS")
    console.print("  FSHIP_PARALLEL_BUILDS=1           Enable parallel APK+IPA builds\n")
    console.print("  [dim]Example .env.qa:[/dim]")
    console.print("  APPIDANDROID=1:123456:android:abcdef...")
    console.print("  APPIDIOS=1:987654:ios:fedcba...\n")

    console.print("[bold]SETUP[/bold]")
    console.print("  fship init              Interactive setup")
    console.print("  fship validate          Check all tools and config")
    console.print("  fship pre-check qa      Pre-flight checks before release\n")


@app.command()
def version():
    """Show fship version."""
    from fship import __version__

    console.print(f"fship {__version__}")


@app.command()
def upgrade():
    """Upgrade fship to the latest version (uses pipx or pip, whichever installed it)."""
    from fship.operations.upgrade import upgrade_fship

    _guard(upgrade_fship)


# Short, memorable names. The original names keep working but are hidden from --help.
SHORT_NAMES = {
    "ship": "release",
    "multi": "multi-release",
    "pub": "publish",
    "check": "pre-check",
    "flavor": "flavors",
    "sync": "firebase",
    "keys": "firebase-env",
    "env": "envs",
    "pull": "api-log",
    "title": "app-name",
}
HIDDEN_ONLY = ["gen"]  # replaced by `fix`


def _register_short_names() -> None:
    by_name = {
        (info.name or info.callback.__name__.replace("_", "-")): info
        for info in app.registered_commands
    }
    for short, long in SHORT_NAMES.items():
        info = by_name[long]
        app.command(short, context_settings=info.context_settings, help=info.help)(info.callback)
        info.hidden = True
    for name in HIDDEN_ONLY:
        by_name[name].hidden = True


_register_short_names()


if __name__ == "__main__":
    app()
