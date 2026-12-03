"""Read-only shared observation regression fixtures."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analyzers import ple_analyzer as ple, namespace_analyzer as ns
from core import wizard_evidence as ev

class SharedObservationTests(unittest.TestCase):
    def test_shared_scan_exact_identity_and_hardlinks(self):
        with TemporaryDirectory() as d:
            root=Path(d); proc=root/"proc"; pid=proc/"1"
            (pid/"fd").mkdir(parents=True); (pid/"fdinfo").mkdir()
            a=root/"a"; b=root/"b"; alias=root/"alias"
            a.write_bytes(b"a"); b.write_bytes(b"b"); os.link(a,alias)
            s=a.stat()
            (pid/"maps").write_text(f"1000-2000 r--s 0 {os.major(s.st_dev):x}:{os.minor(s.st_dev):x} {s.st_ino} /fixture\n")
            (pid/"stat").write_text("1 (fixture) S "+"0 "*18+"42 0\n")
            (pid/"fd/7").symlink_to(b)
            (pid/"fdinfo/7").write_text("flags: 0100002\n")
            with patch.object(ple,"pid_set",wraps=ple.pid_set) as sets, patch.object(ple,"parse_maps",wraps=ple.parse_maps) as maps:
                batch=ple.scan_many([a,b,alias,root/"missing"],proc,detailed=False)
            self.assertEqual(sets.call_count,2)
            self.assertEqual(maps.call_count,1)
            self.assertEqual(batch["shared_scan"]["unique_identities"],2)
            self.assertEqual(batch["shared_scan"]["target_count"],3)
            self.assertEqual(batch["shared_scan"]["pid_traversals"],1)
            rows=batch["targets"]
            self.assertEqual(len(rows[str(a)]["mapping"]["matches"]),1)
            self.assertEqual(rows[str(a)]["mapping"]["matches"],rows[str(alias)]["mapping"]["matches"])
            self.assertEqual(rows[str(a)]["mapping"]["fd_matches"],[])
            self.assertEqual(rows[str(b)]["mapping"]["matches"],[])
            self.assertEqual(rows[str(b)]["mapping"]["fd_matches"][0]["access"],"READ_WRITE")
            self.assertIn(str(root/"missing"),batch["invalid"])
            self.assertFalse(batch["complete"])

    def test_identity_drift(self):
        with TemporaryDirectory() as d:
            p=Path(d); target=p/"target"; target.touch()
            proc=p/"proc"; proc.mkdir()
            before=ple.file_identity(target); after=before.copy(); after[2]+=1
            with patch.object(ple,"file_identity",side_effect=[before,after]):
                row=ple.scan_many([target],proc)["targets"][str(target)]
            self.assertEqual(row["identity_status"],"UNVERIFIED")
            self.assertEqual(row["identity_after"],after)

    def test_batch_wizard_failure_preserves_order_and_blocked(self):
        with patch.object(ns,"observe_many",side_effect=OSError("fixture")) as observe:
            report=ev.target_report(["/a","/b"])
        observe.assert_called_once_with(["/a","/b"])
        self.assertEqual([r["path"] for r in report["targets"]],["/a","/b"])
        self.assertTrue(all(r["evidence"]["status"]=="UNVERIFIED" for r in report["targets"]))
        self.assertEqual(report["authorization"],"BLOCKED")
        self.assertFalse(report["complete"])

    def test_namespace_batch_isolates_invalid_paths(self):
        with TemporaryDirectory() as d:
            p=Path(d); target=p/"target"; target.touch()
            proc=p/"proc"; proc.mkdir()
            with patch.object(ns,"scan_many",side_effect=lambda paths:ple.scan_many(paths,proc)), patch.object(ns,"namespaces",return_value={"complete":False}), patch.object(ns,"docker_pids",return_value=[]), patch.object(ns,"lsof_observation",return_value={"status":"NOT_OBSERVED","pids":[]}):
                report=ev.target_report([str(target),"relative",str(p/"missing")])
            self.assertEqual([r["evidence"]["status"] for r in report["targets"]],["NOT_OBSERVED","UNVERIFIED","UNVERIFIED"])
            self.assertEqual(report["authorization"],"BLOCKED")
            self.assertFalse(report["complete"])

if __name__=="__main__": unittest.main()
