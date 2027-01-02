import json
import os
from pathlib import Path

from core.paths import dt_path
from core.identity.identity_journal import IdentityJournal
from core.identity.identity_growth import IdentityGrowth
from core.self_correction.correction_engine import SelfCorrectionEngine


CRITICAL_FILES = (
    ("identity", "genesis_identity.json"),
    ("self", "self_model.json"),
    ("identity", "journal.jsonl"),
)


def audit_system_integrity():
    checks = []

    journal = IdentityJournal()
    journal_valid, journal_count, journal_status = journal.verify_chain()
    checks.append({
        "component": "identity_journal",
        "status": "ok" if journal_valid else "integrity_error",
        "count": journal_count,
        "detail": journal_status,
    })

    growth = IdentityGrowth()
    growth_valid, growth_count, growth_status = growth.verify_chain()
    checks.append({
        "component": "identity_growth",
        "status": "ok" if growth_valid else "integrity_error",
        "count": growth_count,
        "detail": growth_status,
    })

    corrections = SelfCorrectionEngine(create_parent=False)
    corrections.load_corrections()
    checks.append({
        "component": "correction_history",
        "status": "ok" if not corrections.read_errors else "integrity_error",
        "count": len(corrections.load_corrections()),
        "detail": "readable" if not corrections.read_errors else "malformed records",
    })

    data_dir = dt_path("".join(("dat", "a")))
    for relative_parts in CRITICAL_FILES:
        relative = os.path.join(*relative_parts)
        path = Path(data_dir) / relative
        checks.append({
            "component": "file:" + relative,
            "status": "present" if path.is_file() else "missing",
            "count": 1 if path.is_file() else 0,
            "detail": str(path),
        })

    identity_path = Path(dt_path("data/identity/genesis_identity.json"))
    try:
        identity = json.loads(identity_path.read_text(encoding="utf-8"))
        required = {
            "system_name", "genesis_id", "instance_id",
            "genesis_timestamp", "origin_repository",
            "canonical_identity", "current_host", "lineage_depth", "status",
        }
        if not isinstance(identity, dict) or not required.issubset(identity):
            raise ValueError("identity record has an invalid structure")
        genesis_detail = {
            "system": identity["system_name"],
            "instance_id": identity["instance_id"],
            "origin": identity["origin_repository"],
            "status": identity["status"],
        }
        genesis_status = "ok"
    except FileNotFoundError:
        genesis_detail = "identity file is missing"
        genesis_status = "missing"
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        genesis_detail = str(exc)
        genesis_status = "integrity_error"
    checks.append({
        "component": "genesis_identity",
        "status": genesis_status,
        "count": 1 if genesis_status == "ok" else 0,
        "detail": genesis_detail,
    })

    errors = [
        check for check in checks
        if check["status"] not in ("ok", "present")
    ]
    return {
        "status": "degraded" if errors else "operational",
        "integrity_errors": len(errors),
        "checks": checks,
    }
