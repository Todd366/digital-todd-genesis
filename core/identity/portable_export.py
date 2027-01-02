import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from core.paths import dt_path


DEFAULT_EXPORT_ROOT = dt_path("data/exports")
INCLUDED_FILES = (
    ("identity", "journal.jsonl"),
    ("todd_profile", "ideas.jsonl"),
    ("todd_profile", "self_created_skills.jsonl"),
    ("corrections", "corrections.jsonl"),
    ("conversation_preferences.json",),
    ("self", "self_model.json"),
)


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_portable_export(export_root=None):
    root = Path(export_root or DEFAULT_EXPORT_ROOT)
    root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    final_dir = root / ("digital-todd-" + timestamp)
    if final_dir.exists():
        final_dir = root / ("digital-todd-" + timestamp + "-2")
    temp_dir = Path(tempfile.mkdtemp(prefix=".export-", dir=str(root)))

    manifest = {
        "format": "digital-todd-portable-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": [],
        "excluded": [
            "passphrase hash",
            "speaker authentication state",
            "cloud credentials",
            "network credentials",
        ],
    }
    try:
        repo_root = Path(dt_path(""))
        for relative_parts in INCLUDED_FILES:
            relative = os.path.join("data", *relative_parts)
            source = repo_root / relative
            if not source.is_file():
                continue
            target = temp_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            manifest["files"].append({
                "path": relative,
                "sha256": _sha256(target),
                "bytes": target.stat().st_size,
            })
        manifest_path = temp_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(temp_dir, final_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    return final_dir


def verify_portable_export(export_dir):
    export_dir = Path(export_dir)
    manifest_path = export_dir / "manifest.json"
    if not manifest_path.is_file():
        return {
            "valid": False,
            "errors": ["manifest.json is missing"],
            "verified_files": 0,
        }
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
        return {
            "valid": False,
            "errors": ["manifest is unreadable: " + str(exc)],
            "verified_files": 0,
        }
    if manifest.get("format") != "digital-todd-portable-v1":
        return {
            "valid": False,
            "errors": ["unsupported export format"],
            "verified_files": 0,
        }
    errors = []
    verified = 0
    for item in manifest.get("files", []):
        relative = str(item.get("path", "")).replace("\\", "/")
        if not relative or relative.startswith("/") or ".." in relative.split("/"):
            errors.append("unsafe manifest path: " + relative)
            continue
        path = export_dir / relative
        if not path.is_file():
            errors.append("missing file: " + relative)
            continue
        actual = _sha256(path)
        expected = item.get("sha256")
        if actual != expected:
            errors.append("hash mismatch: " + relative)
            continue
        if path.stat().st_size != item.get("bytes"):
            errors.append("size mismatch: " + relative)
            continue
        verified += 1
    return {
        "valid": not errors,
        "errors": errors,
        "verified_files": verified,
    }


def restore_portable_export_to_staging(export_dir, staging_dir):
    verification = verify_portable_export(export_dir)
    if not verification["valid"]:
        raise RuntimeError(
            "Export verification failed: " + "; ".join(verification["errors"])
        )
    source = Path(export_dir)
    staging = Path(staging_dir)
    if staging.exists():
        raise RuntimeError("Staging directory already exists.")
    staging.mkdir(parents=True)
    manifest = json.loads(
        (source / "manifest.json").read_text(encoding="utf-8")
    )
    for item in manifest["files"]:
        relative = item["path"].replace("\\", "/")
        source_file = source / relative
        target_file = staging / relative
        target_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_file, target_file)
    shutil.copy2(source / "manifest.json", staging / "manifest.json")
    staged_verification = verify_portable_export(staging)
    if not staged_verification["valid"]:
        raise RuntimeError(
            "Staged restore verification failed: "
            + "; ".join(staged_verification["errors"])
        )
    return {
        "staging_dir": str(staging),
        "verified_files": staged_verification["verified_files"],
    }
