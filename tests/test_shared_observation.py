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

    def test_deleted_open_fd_matches_original_identity(self):
        with TemporaryDirectory() as d:
            root=Path(d); proc=root/"proc"; pid=proc/"1"
            (pid/"fd").mkdir(parents=True); (pid/"fdinfo").mkdir()
            target=root/"target"; target.write_bytes(b"data")
            (pid/"stat").write_text("1 (fixture) S "+"0 "*18+"42 0\n")
            (pid/"maps").write_text("")
            with target.open("rb") as handle:
                identity=ple.file_identity(target)
                target.unlink()
                (pid/"fd/7").symlink_to(f"/proc/self/fd/{handle.fileno()}")
                (pid/"fdinfo/7").write_text("flags: 0100000\n")
                result=ple._scan(proc,{ple.identity_key(identity)},False)
                self.assertEqual(result["fd_matches"][0]["deleted_status"],"UNLINKED_OBSERVED")
                self.assertEqual(result["fd_matches"][0]["link_count"],0)
                self.assertFalse(result["complete"])

    def test_namespace_partial_and_stable_counts(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            for number in (1,2):
                p=root/str(number); (p/"ns").mkdir(parents=True)
                (p/"stat").write_text(f"{number} (fixture) S "+"0 "*18+"42 0\n")
                (p/"ns/pid").symlink_to("pid:[100]")
                (p/"ns/mnt").symlink_to("mnt:[200]")
            (root/"1/status").write_text("NSpid:\t1\t10\n")
            report=ns.namespaces(root)
            self.assertEqual(report["pids_seen"],2)
            self.assertEqual(report["pids_read"],1)
            self.assertEqual(report["observed_pid_namespaces"],["pid:[100]"])
            self.assertEqual(report["error_counts"],{"RACE_POSSIBLE":1})
            self.assertFalse(report["complete"])

    def test_preview_coverage_counts_all_61(self):
        rows=[{"path":f"/fixture/{i}","evidence":{"status":"NOT_OBSERVED" if i<20 else "UNVERIFIED",
               "complete":False,"mapping":{"matches":[],"fd_matches":[]}}} for i in range(61)]
        result=ev.summarize({"targets":rows,"authorization":"BLOCKED","complete":False})
        self.assertEqual(result["target_summary_coverage"],{"total":61,"shown":20,"omitted":41})
        self.assertEqual(result["all_target_status_counts"],{"NOT_OBSERVED":20,"UNVERIFIED":41})
        self.assertEqual(result["all_target_coverage"]["complete"],0)
        self.assertEqual(result["authorization"],"BLOCKED")

    def test_fd_mount_id_parser(self):
        self.assertEqual(ple.fd_mount_id("flags: 0100000\nmnt_id: 42\n"),42)
        self.assertIsNone(ple.fd_mount_id("flags: 0100000\n"))
        for raw in ("mnt_id: x","mnt_id: 0","mnt_id: 1\nmnt_id: 2"):
            with self.assertRaises(ValueError): ple.fd_mount_id(raw)

    def test_mountinfo_scope_and_device_correlation(self):
        with TemporaryDirectory() as d:
            root=Path(d); p=root/"1"; (p/"ns").mkdir(parents=True)
            (p/"stat").write_text("1 (fixture) S "+"0 "*18+"42 0\n")
            (p/"ns/mnt").symlink_to("mnt:[100]")
            (p/"mountinfo").write_text(r"7 1 8:1 /sub /path\040with\040space rw - ext4 /dev/test rw"+"\n")
            scope={"processes":[{"pid":1,"status":"OBSERVED","start_before":42,"mount_ns":"mnt:[100]"}]}
            fd={"pid":1,"pid_start_time":42,"mount_id":7,"mount_id_status":"OBSERVED","device":[8,1]}
            mapping={"fd_matches":[fd.copy(),{**fd,"device":[8,2]},{**fd,"pid_start_time":41}]}
            ns.correlate_fd_mounts(mapping,scope,root)
            first,second,third=mapping["fd_matches"]
            self.assertEqual(first["mount_correlation"]["status"],"NAMESPACE_MOUNT_MATCH_OBSERVED")
            self.assertEqual(first["mount_correlation"]["mount"]["mount_point"],"/path with space")
            self.assertEqual(first["mount_correlation"]["host_backing_path"],"UNVERIFIED")
            self.assertEqual(second["mount_correlation"]["status"],"UNVERIFIED")
            self.assertEqual(third["mount_correlation"]["status"],"UNVERIFIED")
            (p/"ns/mnt").unlink()
            (p/"ns/mnt").symlink_to("mnt:[200]")
            ns.correlate_fd_mounts(mapping,scope,root)
            self.assertEqual(first["mount_correlation"]["status"],"UNVERIFIED")
            self.assertEqual(first["mount_correlation"]["error"]["kind"],"RACE_POSSIBLE")

    def test_invalid_mountinfo(self):
        line="7 1 8:1 / / rw - ext4 /dev/test rw"
        for raw in ("broken",line+"\n"+line):
            with self.assertRaises(ValueError): ns.parse_mountinfo(raw)

    def test_shared_errors_count_once_for_61_paths(self):
        with TemporaryDirectory() as d:
            root=Path(d); proc=root/"proc"; pid=proc/"1"
            (pid/"fd").mkdir(parents=True)
            (pid/"stat").write_text("1 (fixture) S "+"0 "*18+"42 0\n")
            targets=[root/f"target-{i}" for i in range(61)]
            for target in targets: target.touch()
            batch=ple.scan_many(targets,proc,detailed=False)
            shared=batch["shared_scan"]
            self.assertEqual(shared["target_count"],61)
            self.assertEqual(shared["unique_identities"],61)
            self.assertEqual(shared["error_event_count"],1)
            self.assertEqual(shared["error_counts"],{"RACE_POSSIBLE":1})
            self.assertEqual(shared["error_source_counts"],{"maps/smaps":1})
            self.assertEqual(shared["pid_coverage"]["maps_not_read"],1)
            self.assertEqual(shared["pid_coverage"]["stable_pids"],1)
            self.assertEqual(sum(len(r["mapping"]["errors"]) for r in batch["targets"].values()),61)
            self.assertFalse(batch["complete"])

    def test_alias_unique_match_and_invalid_coverage(self):
        with TemporaryDirectory() as d:
            root=Path(d); proc=root/"proc"; pid=proc/"1"
            (pid/"fd").mkdir(parents=True)
            (pid/"stat").write_text("1 (fixture) S "+"0 "*18+"42 0\n")
            target=root/"target"; target.touch()
            alias=root/"alias"; os.link(target,alias)
            st=target.stat()
            (pid/"maps").write_text(f"1000-2000 r--s 0 {os.major(st.st_dev):x}:{os.minor(st.st_dev):x} {st.st_ino} /fixture\n")
            batch=ple.scan_many([target,alias,root/"missing"],proc,detailed=False)
            shared=batch["shared_scan"]
            self.assertEqual(shared["alias_path_count"],1)
            self.assertEqual(shared["invalid_target_count"],1)
            self.assertEqual(shared["unique_identity_match_counts"],{"maps":1,"fd":0})
            self.assertEqual(sum(len(r["mapping"]["matches"]) for r in batch["targets"].values()),2)

    def test_no_valid_targets_skips_observation(self):
        with TemporaryDirectory() as d:
            paths=[str(Path(d)/"missing"),"relative"]
            with patch.object(ple,"_scan") as scan, patch.object(ns,"namespaces") as scope, patch.object(ns,"docker_pids") as docker, patch.object(ns,"lsof_observation") as lsof:
                report=ns.observe_many(paths)
            for mock in (scan,scope,docker,lsof): mock.assert_not_called()
            self.assertIsNone(report["shared_scan"])
            coverage=report["observation_coverage"]
            self.assertEqual(coverage["selected_paths"],2)
            self.assertEqual(coverage["valid_paths"],0)
            self.assertEqual(coverage["invalid_paths"],2)
            self.assertEqual(coverage["shared_scan_status"],"NOT_RUN")
            self.assertEqual(coverage["lsof_status_counts"],{"NOT_RUN":2})
            self.assertIsNone(coverage["namespace_scope"]["pids_seen"])
            self.assertEqual(report["authorization"],"BLOCKED")

    def test_shared_final_pid_scope_unknown_and_changed(self):
        with TemporaryDirectory() as d:
            root=Path(d); proc=root/"proc"; proc.mkdir()
            target=root/"target"; target.touch()
            with patch.object(ple,"pid_set",side_effect=[[],OSError(13,"denied")]):
                coverage=ple.scan_many([target],proc)["shared_scan"]["pid_coverage"]
            for field in ("final_pids","pids_added","pids_removed"):
                self.assertIsNone(coverage[field])
            with patch.object(ple,"pid_set",side_effect=[[],[2]]):
                coverage=ple.scan_many([target],proc)["shared_scan"]["pid_coverage"]
            self.assertEqual(coverage["final_pids"],1)
            self.assertEqual(coverage["pids_added"],1)
            self.assertEqual(coverage["pids_removed"],0)

    def test_summary_exposes_coverage_and_blocker_omissions(self):
        coverage={"selected_paths":61,"valid_paths":60,"invalid_paths":1,"complete":False}
        shared={"error_event_count":3}
        summary=ev.summarize({"observation_coverage":coverage,"shared_scan":shared,"authorization":"BLOCKED"})
        self.assertEqual(summary["observation_coverage"],coverage)
        self.assertEqual(summary["shared_scan"],shared)
        self.assertEqual(summary["authorization"],"BLOCKED")
        summary=ev.summarize({"kind":"FIELD_EVIDENCE_REVIEW","fresh_intent":{"blockers":list(range(25))}})
        self.assertEqual(summary["fresh_blockers_coverage"],{"total":25,"shown":20,"omitted":5})

if __name__=="__main__": unittest.main()
