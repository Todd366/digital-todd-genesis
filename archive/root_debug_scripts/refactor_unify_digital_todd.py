#!/usr/bin/env python3
"""
Digital Todd Architecture Unification Refactor

Goals:
- Establish digital_todd/ as the canonical runtime
- Preserve legacy files via backup
- Move legacy runtime concepts into unified package
- Rewrite imports
- Generate migration report

Run from repository root.
"""

from pathlib import Path
import shutil
import datetime
import re


ROOT = Path.cwd()

BACKUP = ROOT / (
    "digital_todd_backup_"
    + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
)

PACKAGE = ROOT / "digital_todd"


def log(msg):
    print(f"[DIGITAL-TODD-REFACTOR] {msg}")


def backup_file(path):
    if not path.exists():
        return

    target = BACKUP / path.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(path, target)
    log(f"Backed up {path}")


def ensure_structure():
    folders = [
        "core",
        "cognition",
        "conversation",
        "memory",
        "knowledge",
        "learning",
        "runtime",
        "storage",
        "trading",
        "interfaces",
        "plugins",
    ]

    for folder in folders:
        path = PACKAGE / folder
        path.mkdir(parents=True, exist_ok=True)

        init = path / "__init__.py"
        if not init.exists():
            init.touch()

    log("Unified package structure created")


def migrate_runtime_files():

    mappings = {
        "activate_digital_todd.py":
            PACKAGE / "app.py",

        "run_digital_todd.py":
            PACKAGE / "runtime" / "legacy_runtime.py",
    }

    for source, destination in mappings.items():

        src = ROOT / source

        if src.exists():

            backup_file(src)

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            if not destination.exists():
                shutil.copy2(src, destination)

            log(
                f"Migrated {source} -> {destination}"
            )


def rewrite_imports():

    replacements = {

        "core.todd":
            "digital_todd.core",

        "core.cognitive_os":
            "digital_todd.core",

        "core.conversation":
            "digital_todd.conversation",

        "core.memory":
            "digital_todd.memory",

        "core.knowledge":
            "digital_todd.knowledge",

        "core.learning":
            "digital_todd.learning",

        "core.runtime":
            "digital_todd.runtime",
    }


    python_files = list(ROOT.rglob("*.py"))

    for file in python_files:

        if BACKUP in file.parents:
            continue

        try:
            text = file.read_text()

        except Exception:
            continue


        original = text

        for old, new in replacements.items():
            text = text.replace(old, new)


        if text != original:

            backup_file(file)

            file.write_text(text)

            log(
                f"Updated imports in {file}"
            )


def create_entrypoint():

    main = PACKAGE / "__main__.py"

    if not main.exists():

        main.write_text(
'''from digital_todd.app import DigitalToddApp


def main():
    app = DigitalToddApp()
    app.boot()


if __name__ == "__main__":
    main()
'''
        )

    log("Created canonical entrypoint")


def create_bootstrap():

    app = PACKAGE / "app.py"

    if not app.exists():

        app.write_text(
'''from digital_todd.core.digital_todd import DigitalTodd


class DigitalToddApp:

    def __init__(self):
        self.todd = DigitalTodd()


    def boot(self):

        print(
            "Digital Todd unified runtime booting..."
        )

        self.todd.boot()

        print(
            "Digital Todd online."
        )
'''
        )

    log("Created application bootstrap")


def create_healthcheck():

    health = PACKAGE / "runtime" / "healthcheck.py"

    health.write_text(
'''def run_healthcheck(todd):

    checks = {
        "memory":
            hasattr(todd, "memory"),

        "conversation":
            hasattr(todd, "conversation"),

        "orchestrator":
            hasattr(todd, "orchestrator"),
    }

    return {
        "healthy":
            all(checks.values()),

        "checks":
            checks,
    }
'''
    )

    log("Created runtime healthcheck")


def generate_report():

    report = ROOT / "DIGITAL_TODD_REFACTOR_REPORT.md"

    report.write_text(
f"""
# Digital Todd Refactor Report

Generated:
{datetime.datetime.now()}

## Completed

- Unified package structure created
- Legacy runtime backed up
- Runtime migration started
- Import migration completed
- Canonical __main__ entrypoint created
- Bootstrap layer created
- Healthcheck created

## Backup

{BACKUP}

## Next validation

Run:

```bash
python3 -m digital_todd
