"""Scaffold a reactive_forms form with enum keys and a GetX controller."""

import re
import subprocess
from pathlib import Path
from rich.console import Console

from fship.errors import ValidationError
from fship.operations.clean_arch import FEATURES_DIR, NAME_RE, pascal, validate_name

console = Console()

# type -> (dart type, validators, extra ReactiveTextField args)
TYPES = {
    "string": ("String", ["Validators.required"], ""),
    "email": ("String", ["Validators.required", "Validators.email"], "keyboardType: TextInputType.emailAddress,"),
    "password": ("String", ["Validators.required", "Validators.minLength(6)"], "obscureText: true,"),
    "int": ("int", ["Validators.required"], "keyboardType: TextInputType.number,"),
    "double": ("double", ["Validators.required"], "keyboardType: const TextInputType.numberWithOptions(decimal: true),"),
    "bool": ("bool", [], ""),
}


def camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(p.capitalize() for p in rest)


def parse_fields(specs: list[str]) -> list[tuple[str, str]]:
    """Parse `name` or `name:type` specs into (name, type) pairs."""
    fields = []
    for spec in specs:
        name, _, kind = spec.partition(":")
        kind = kind or "string"
        if not NAME_RE.match(name):
            raise ValidationError(f"Invalid field name {name!r}. Use snake_case (e.g. first_name).")
        if kind not in TYPES:
            raise ValidationError(f"Unknown field type {kind!r} for {name}. Use: {', '.join(TYPES)}.")
        if any(name == n for n, _ in fields):
            raise ValidationError(f"Duplicate field: {name}")
        fields.append((name, kind))
    return fields


def _controller(P: str, fields: list[tuple[str, str]]) -> str:
    keys = ",\n".join(f"  {camel(n)}" for n, _ in fields)
    controls = []
    for n, kind in fields:
        dart, validators, _ = TYPES[kind]
        v = f"validators: [{', '.join(validators)}]" if validators else ""
        init = "value: false" if kind == "bool" else ""
        args = ", ".join(a for a in (init, v) if a)
        controls.append(f"    {P}FormKey.{camel(n)}.name: FormControl<{dart}>({args}),")
    return f"""import 'package:get/get.dart';
import 'package:reactive_forms/reactive_forms.dart';

enum {P}FormKey {{
{keys},
}}

class {P}FormController extends GetxController {{
  final form = FormGroup({{
{chr(10).join(controls)}
  }});

  void submit() {{
    if (form.invalid) {{
      form.markAllAsTouched();
      return;
    }}
    // TODO: submit `form.value` (keys are {P}FormKey.<field>.name).
  }}

  @override
  void onClose() {{
    form.dispose();
    super.onClose();
  }}
}}
"""


def _widget(name: str, P: str, fields: list[tuple[str, str]]) -> str:
    rows = []
    for n, kind in fields:
        dart, _, extra = TYPES[kind]
        key = f"{P}FormKey.{camel(n)}.name"
        label = n.replace("_", " ").capitalize()
        if kind == "bool":
            rows.append(f"              ReactiveCheckboxListTile(\n            formControlName: {key},\n            title: const Text('{label}'),\n          ),")
        else:
            extra_line = f"\n            {extra}" if extra else ""
            rows.append(
                f"          ReactiveTextField<{dart}>(\n            formControlName: {key},\n"
                f"            decoration: const InputDecoration(labelText: '{label}'),{extra_line}\n          ),"
            )
    body = "\n          const SizedBox(height: 16),\n".join(rows)
    return f"""import 'package:flutter/material.dart';
import 'package:get/get.dart';
import 'package:reactive_forms/reactive_forms.dart';

import '{name}_form_controller.dart';

class {P}Form extends StatelessWidget {{
  const {P}Form({{super.key, this.tag}});

  /// Use a different tag per instance when the form appears more than once.
  final String? tag;

  @override
  Widget build(BuildContext context) {{
    return GetBuilder<{P}FormController>(
      init: {P}FormController(),
      tag: tag,
      builder: (controller) {{
        return ReactiveForm(
          formGroup: controller.form,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
{body}
              const SizedBox(height: 24),
              ReactiveFormConsumer(
                builder: (context, form, child) => ElevatedButton(
                  onPressed: form.valid ? controller.submit : null,
                  child: const Text('Submit'),
                ),
              ),
            ],
          ),
        );
      }},
    );
  }}
}}
"""


def _ensure_dependency(root: Path) -> None:
    pubspec = (root / "pubspec.yaml").read_text()
    if re.search(r"^\s+reactive_forms:", pubspec, re.M):
        return
    try:
        result = subprocess.run(["flutter", "pub", "add", "reactive_forms"], cwd=root, check=False)
        ok = result.returncode == 0
    except FileNotFoundError:
        ok = False
    if not ok:
        console.print("[yellow]⚠ Could not add reactive_forms. Run: flutter pub add reactive_forms[/yellow]")


def create_form(
    name: str,
    field_specs: list[str],
    feature: str = None,
    force: bool = False,
    root: Path = None,
    add_dependency: bool = True,
) -> list[Path]:
    """Create <name>_form.dart and <name>_form_controller.dart (enum keys + FormGroup).

    Shared: lib/core/forms/<name>/. With a feature:
    lib/features/<feature>/presentation/forms/<name>/.
    """
    validate_name(name)
    if feature:
        validate_name(feature)
    fields = parse_fields(field_specs)
    if not fields:
        raise ValidationError("Give at least one field, e.g. email:email password:password")
    root = root or Path.cwd()
    if not (root / "pubspec.yaml").exists():
        raise ValidationError("pubspec.yaml not found. Run from the Flutter project root.")

    base = root / FEATURES_DIR / feature / "presentation" / "forms" if feature else root / "lib" / "core" / "forms"
    folder = base / name
    P = pascal(name)
    files = {
        folder / f"{name}_form.dart": _widget(name, P, fields),
        folder / f"{name}_form_controller.dart": _controller(P, fields),
    }

    written = []
    for path, content in files.items():
        if path.exists() and not force:
            console.print(f"[yellow]⚠ skipped (exists):[/yellow] {path.relative_to(root)}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        console.print(f"[green]✓[/green] {path.relative_to(root)}")
        written.append(path)
    if add_dependency:
        _ensure_dependency(root)
    return written
