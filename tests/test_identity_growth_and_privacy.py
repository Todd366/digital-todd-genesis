import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.identity.guest_policy import allowed, policy_for
from core.identity.identity_growth import IdentityGrowth
from core.identity.portable_export import (
    create_portable_export,
    verify_portable_export,
    restore_portable_export_to_staging,
)
from core.identity.system_integrity import audit_system_integrity


class GuestPolicyTests(unittest.TestCase):
    def test_guest_cannot_use_private_or_gated_actions(self):
        policy = policy_for(False)
        for action in (
            "remember_todd_profile",
            "record_correction",
            "supersede_belief",
            "export_private_memory",
            "cloud_teacher",
            "trade_execution",
            "read_todd_journal",
            "identity_growth",
        ):
            self.assertFalse(policy[action], action)
            self.assertFalse(allowed(action, False), action)

    def test_verified_todd_has_explicit_policy_surface(self):
        policy = policy_for(True)
        self.assertTrue(policy["record_correction"])
        self.assertTrue(policy["export_private_memory"])
        self.assertTrue(policy["people_profiles"])
        self.assertTrue(policy["sandbox_actions"])
        self.assertFalse(policy["trade_execution"])
        self.assertFalse(policy["cloud_teacher"])


class IdentityGrowthTests(unittest.TestCase):
    def test_growth_digest_is_hash_chained_and_verified(self):
        with tempfile.TemporaryDirectory() as d:
            growth = IdentityGrowth(os.path.join(d, "growth.jsonl"))
            growth.record({"journal_entries": 4, "correction_records": 1})
            growth.record({"journal_entries": 5, "correction_records": 2})
            valid, count, status = growth.verify_chain()
            self.assertTrue(valid)
            self.assertEqual(count, 2)
            self.assertEqual(status, "ok")
            latest = growth.latest()
            self.assertEqual(latest["source_counts"]["journal_entries"], 5)

    def test_tampered_growth_digest_fails_verification(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "growth.jsonl")
            growth = IdentityGrowth(path)
            growth.record({"journal_entries": 4})
            with open(path, "r", encoding="utf-8") as fh:
                record = json.loads(fh.readline())
            record["source_counts"]["journal_entries"] = 99
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")
            valid, count, status = growth.verify_chain()
            self.assertFalse(valid)
            self.assertIn("hash", status)


class PortableExportTests(unittest.TestCase):
    def test_export_excludes_authentication_and_network_secrets(self):
        with tempfile.TemporaryDirectory() as d:
            target = create_portable_export(d)
            manifest = json.loads(
                (target / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["format"], "digital-todd-portable-v1")
            self.assertIn("passphrase hash", manifest["excluded"])
            self.assertIn("network credentials", manifest["excluded"])
            self.assertTrue((target / "manifest.json").is_file())

    def test_portable_export_verifies_and_restores_to_staging(self):
        with tempfile.TemporaryDirectory() as d:
            export_root = os.path.join(d, "exports")
            target = create_portable_export(export_root)
            verification = verify_portable_export(target)
            self.assertTrue(
                verification["valid"],
                verification["errors"],
            )
            staging = os.path.join(d, "staging")
            restored = restore_portable_export_to_staging(target, staging)
            self.assertGreaterEqual(restored["verified_files"], 0)
            staged_verification = verify_portable_export(staging)
            self.assertTrue(staged_verification["valid"])

    def test_tampered_export_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            target = create_portable_export(os.path.join(d, "exports"))
            manifest = json.loads(
                (target / "manifest.json").read_text(encoding="utf-8")
            )
            if manifest["files"]:
                relative = manifest["files"][0]["path"]
                file_path = target / relative
                file_path.write_text("tampered", encoding="utf-8")
                verification = verify_portable_export(target)
                self.assertFalse(verification["valid"])
                self.assertTrue(
                    any("hash mismatch" in error for error in verification["errors"])
                )


class SystemIntegrityTests(unittest.TestCase):
    def test_integrity_audit_returns_structured_status(self):
        audit = audit_system_integrity()
        self.assertIn(audit["status"], ("operational", "degraded"))
        self.assertIn("integrity_errors", audit)
        components = {check["component"] for check in audit["checks"]}
        self.assertIn("identity_journal", components)
        self.assertIn("identity_growth", components)
        self.assertIn("genesis_identity", components)

    def test_missing_identity_audit_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_root = Path(tmp) / "data"
            with patch("core.identity.system_integrity.dt_path",
                       side_effect=lambda relative: str(data_root / relative)):
                audit = audit_system_integrity()
            identity = data_root / "data" / "identity" / "genesis_identity.json"
            self.assertFalse(identity.exists())
            check = next(
                item for item in audit["checks"]
                if item["component"] == "genesis_identity"
            )
            self.assertEqual(check["status"], "missing")


if __name__ == "__main__":
    unittest.main()
