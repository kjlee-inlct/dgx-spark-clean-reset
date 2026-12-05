"""WP1-D integration: real temporary files and synthetic proc, no real Docker/sudo."""
import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analyzers import ple_analyzer as ple, namespace_analyzer as ns
from core import wizard_evidence as ev, field_evidence as field, compact_report as cr
import reset_plan as rp


class WP1DIntegrationTests(unittest.TestCase):
    def test_61_targets_observation_to_persistence_and_field(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            proc = root / "proc"
            pid = proc / "1"
            (pid / "fd").mkdir(parents=True)
            (pid / "fdinfo").mkdir()
            (pid / "ns").mkdir()
            (pid / "stat").write_text("1 (fixture) S " + "0 " * 18 + "42 0\n")
            (pid / "ns/pid").symlink_to("pid:[100]")
            (pid / "ns/mnt").symlink_to("mnt:[200]")
            # Missing status deliberately makes namespace evidence partial.
            paths = [root / f"target-{i:02}" for i in range(61)]
            for p in paths[:-1]:
                p.write_bytes(b"fixture")
            os.link(paths[0], paths[-1])
            st = paths[0].stat()
            (pid / "maps").write_text(
                f"1000-2000 r--s 0 {os.major(st.st_dev):x}:{os.minor(st.st_dev):x} {st.st_ino} /fixture\n")
            (pid / "fd/7").symlink_to(paths[1])
            (pid / "fdinfo/7").write_text("flags: 0100002\nmnt_id: 7\n")
            names = list(map(str, paths))
            clock = [0]
            def timed_out(*args, **kwargs):
                clock[0] += kwargs["timeout"]
                raise subprocess.TimeoutExpired("lsof", kwargs["timeout"], output=b"123\n456")
            def run_scope(uid):
                clock[0] = 0
                with patch.object(ns, "scan_many", side_effect=lambda p: ple.scan_many(p, proc, detailed=False)), \
                     patch.object(ns, "namespaces", side_effect=lambda: original_namespaces(proc)), \
                     patch.object(ns, "correlate_fd_mounts", side_effect=lambda m, s, cache=None: original_correlate(m, s, proc, cache)), \
                     patch.object(ns, "docker_pids", side_effect=PermissionError("fixture Docker denied")), \
                     patch.object(ns.os, "geteuid", return_value=uid), \
                     patch.object(ns.time, "monotonic", side_effect=lambda: clock[0]), \
                     patch.object(ns.subprocess, "run", side_effect=timed_out) as runner:
                    report = ev.target_report(names)
                self.assertEqual(runner.call_count, 2)
                return report
            original_namespaces = ns.namespaces
            original_correlate = ns.correlate_fd_mounts
            ordinary, privileged = run_scope(1001), run_scope(0)
            for report in (ordinary, privileged):
                self.assertEqual([r["path"] for r in report["targets"]], names)
                self.assertEqual(report["shared_scan"]["unique_identities"], 60)
                self.assertEqual(report["observation_coverage"]["lsof_status_counts"], {"TIMEOUT": 2, "NOT_RUN": 59})
                self.assertEqual(report["observation_coverage"]["docker_status"], "UNVERIFIED")
                self.assertFalse(report["complete"])
                self.assertEqual(report["authorization"], "BLOCKED")
                rows = report["targets"]
                self.assertEqual(rows[0]["evidence"]["lsof"]["pids"], [123])
                self.assertEqual(rows[-1]["evidence"]["status"], "IN_USE_OBSERVED")
                self.assertEqual(rows[2]["evidence"]["status"], "UNVERIFIED")
                self.assertTrue(rows[1]["evidence"]["mapping"]["fd_matches"])
                self.assertTrue(rows[0]["evidence"]["namespaces"]["errors"])
            identities = []
            for p in paths:
                s = p.stat()
                identities.append({"paths": [str(p)], "device": s.st_dev, "inode": s.st_ino,
                                   "bytes": s.st_size, "mtime_ns": s.st_mtime_ns})
            intent = {"kind": "CLEANUP_INTENT_REVIEW", "mode": "custom",
                      "host_targets": [{"path": str(root), "evidence": {"file_identities": identities}}],
                      "authorization": "BLOCKED", "execution_plan": False}
            with patch.object(ev, "compare_intent", return_value=intent), \
                 patch.object(ev, "target_report", return_value=ordinary), \
                 patch.object(ev, "elevated_target_report", return_value=privileged), \
                 patch.object(ev.m, "ROOT", root):
                packet = field.collect(intent, {}, names, privileged=True)
                saved = ev.save_report("wp1d", packet)
                restored, meta = ev.load_report(saved)
            self.assertTrue(cr.is_compact(json.loads(saved.read_bytes())))
            self.assertEqual(restored, packet)
            self.assertEqual(meta["file_sha256"], hashlib.sha256(saved.read_bytes()).hexdigest())
            self.assertEqual(rp.digest(restored), rp.digest(packet))
            self.assertEqual(restored["intent_digest"], rp.digest(intent))
            self.assertEqual(restored["checks"]["global_writer_fence"], "UNVERIFIED")
            self.assertEqual(restored["authorization"], "BLOCKED")
            self.assertFalse(restored["execution_plan"])
            self.assertEqual(len(restored["target_reviews"]), 61)
            for row in restored["target_reviews"]:
                self.assertEqual(row["writer_fence"], "UNVERIFIED")
                self.assertEqual(row["authorization"], "BLOCKED")
                self.assertEqual([o["effective_uid"] for o in row["observations"]], [1001, 0])
            restored["ordinary"]["targets"][0]["evidence"]["namespaces"]["errors"].clear()
            self.assertTrue(restored["privileged"]["targets"][0]["evidence"]["namespaces"]["errors"])


if __name__ == "__main__":
    unittest.main()
