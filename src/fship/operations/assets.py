"""Asset generation: Android 12 splash icon."""

from pathlib import Path
from rich.console import Console

from fship.errors import BuildError, ValidationError

console = Console()

# Android 12 splash canvas is 1152x1152 with a ~768px safe circle; the icon is scaled to fit inside it.
CANVAS_SIZE = 1152
TARGET_ICON_WIDTH = 620


def create_splash_icon(root: Path = None) -> Path:
    """Center assets/images/app_icon.png on a transparent 1152x1152 canvas.

    Raises:
        ValidationError: If the source icon is missing
        BuildError: If Pillow is not installed or the image cannot be read
    """
    try:
        from PIL import Image
    except ImportError as e:
        raise BuildError("Pillow is required for fship splash. Install it: pipx inject fship Pillow") from e

    root = root or Path.cwd()
    source = root / "assets" / "images" / "app_icon.png"
    if not source.exists():
        raise ValidationError("assets/images/app_icon.png not found")

    try:
        original = Image.open(source).convert("RGBA")
    except Exception as e:
        raise BuildError(f"Failed to decode image: {e}") from e

    console.print(f"Original dimensions: {original.width} x {original.height}")
    scale = TARGET_ICON_WIDTH / original.width
    target_height = round(original.height * scale)
    console.print(f"Resizing icon to: {TARGET_ICON_WIDTH} x {target_height}")

    icon = original.resize((TARGET_ICON_WIDTH, target_height), Image.Resampling.BICUBIC)
    canvas = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), (0, 0, 0, 0))
    x = (CANVAS_SIZE - TARGET_ICON_WIDTH) // 2
    y = (CANVAS_SIZE - target_height) // 2
    canvas.alpha_composite(icon, (x, y))

    out = root / "assets" / "images" / "app_icon_splash.png"
    canvas.save(out, "PNG")
    console.print(f"[green]✓[/green] Created padded splash icon: {out.relative_to(root)} ({CANVAS_SIZE}x{CANVAS_SIZE})")
    return out
