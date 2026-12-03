"""Field-only integration. Temporary files; subprocess and Docker mocked."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from analyzers import namespace_analyzer as ns,system_analyzer as sa,ple_analyzer as ple
from core import field_evidence as field,wizard_evidence as ev

class FieldEvidenceTests(unittest.TestCase):
    @patch("analyzers.namespace_analyzer.subprocess.run")
    def test_lsof_warning_never_absence(self,run):
        run.return_value=SimpleNamespace(stdout="",stderr="permission denied",returncode=1)
        self.assertEqual(ns.lsof_observation("/tmp/model")["status"],"UNVERIFIED")
        run.return_value=SimpleNamespace(stdout="",stderr="",returncode=1)
        self.assertEqual(ns.lsof_observation("/tmp/model")["status"],"NOT_OBSERVED")
        run.return_value=SimpleNamespace(stdout="123\n",stderr="warning",returncode=0)
        self.assertEqual(ns.lsof_observation("/tmp/model")["pids"],[123])
        self.assertEqual(ns.lsof_observation("/tmp/model")["status"],"PARTIAL")
    def test_fd_access(self):
        with TemporaryDirectory() as d:
            p=Path(d); target=p/"model"; target.touch()
            proc=p/"proc"; pid=proc/"1"; (pid/"fd").mkdir(parents=True); (pid/"fdinfo").mkdir()
            (pid/"maps").write_text("")
            (pid/"stat").write_text("1 (test) S "+"0 "*18+"42 0\n")
            (pid/"fd/7").symlink_to(target)
            (pid/"fdinfo/7").write_text("flags:\t0100002\n")
            result=ple.scan(proc,target)
            self.assertEqual(result["fd_matches"][0]["access"],"READ_WRITE")
            self.assertFalse(result["complete"])
    def test_pid_start_time_parenthesized_name(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            (p/"stat").write_text("1 (name with ) spaces) S "+"0 "*18+"123 0\n")
            self.assertEqual(ple.pid_start_time(p),123)
            (p/"stat").write_text("broken")
            with self.assertRaises(ValueError): ple.pid_start_time(p)

    def test_pid_reuse_is_not_clean_absence(self):
        with TemporaryDirectory() as d:
            p=Path(d); pid=p/"1"; pid.mkdir()
            (pid/"maps").write_text("")
            with patch("analyzers.ple_analyzer.pid_start_time",side_effect=[10,20]):
                result=ple.scan(p)
            self.assertEqual(result["pid_observations"],[{"pid":1,"start_before":10,"start_after":20,"stable":False}])
            self.assertEqual(result["error_counts"]["RACE_POSSIBLE"],1)
            self.assertFalse(result["complete"])

    def test_pid_set_drift(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            with patch("analyzers.ple_analyzer.pid_set",side_effect=[[],[9]]):
                result=ple.scan(p)
            self.assertEqual(result["pids_added"],[9])
            self.assertEqual(result["error_counts"]["RACE_POSSIBLE"],1)
            self.assertFalse(result["complete"])

    @patch("analyzers.system_analyzer.command")
    def test_service_properties(self,command):
        command.return_value={"status":"OBSERVED","value":"Id=vllm.service\nMainPID=42\nEnvironment=SECRET\n"}
        result=sa.unit_details("vllm.service","system")
        self.assertEqual(result["properties"],{"Id":"vllm.service","MainPID":"42"})
        self.assertNotIn("Environment"," ".join(command.call_args.args[0]))
        with self.assertRaises(ValueError): sa.unit_details("--bad.service","system")
    def test_target_binding_and_no_global_claim(self):
        with TemporaryDirectory() as d:
            p=Path(d); x=p/"model"; x.write_bytes(b"data")
            tree=ev.tree_evidence(p)
            intent={"host_targets":[{"path":str(p),"evidence":tree}]}
            row=field.candidates(intent)[0]
            evidence={"identity":field.exact_identity(x),"status":"NOT_OBSERVED",
                      "mapping":{"matches":[],"fd_matches":[],"errors":[]},
                      "namespaces":{"errors":[]},"lsof":{"status":"NOT_OBSERVED","pids":[]},
                      "containers":{"status":"OBSERVED"}}
            ordinary={"effective_uid":1000,"targets":[{"path":str(x),"evidence":evidence}]}
            result=field.target_result(row,ordinary)
            self.assertEqual(result["observations"][0]["status"],"NO_USE_OBSERVED_IN_VISIBLE_SCOPE")
            self.assertEqual(result["authorization"],"BLOCKED")
            x.write_bytes(b"changed")
            self.assertEqual(field.target_result(row,ordinary)["observations"][0]["status"],"IDENTITY_UNVERIFIED")
    def test_no_targets_is_blocker(self):
        r=ev.intent_review("custom",[],[],"recover",{})
        self.assertIn({"reason":"NO_TARGETS_SELECTED"},r["blockers"])
    @patch("core.field_evidence.ev.target_report")
    @patch("core.field_evidence.ev.compare_intent")
    def test_stale_selection_blocked(self,compare,observe):
        compare.return_value={"host_targets":[]}
        intent={"kind":"CLEANUP_INTENT_REVIEW","mode":"custom"}
        with self.assertRaises(ValueError): field.collect(intent,{},["/tmp/stale"])
        observe.assert_not_called()
    @patch("core.field_evidence.ev.compare_intent")
    def test_packet_never_executable(self,compare):
        compare.return_value={"host_targets":[],"daemon_match":True,"blockers":[]}
        intent={"kind":"CLEANUP_INTENT_REVIEW","mode":"docker-only"}
        r=field.collect(intent,{},[],source={"integrity":"LOCAL_HASH_MATCH"})
        self.assertFalse(r["execution_plan"])
        self.assertEqual(r["checks"]["global_writer_fence"],"UNVERIFIED")
        self.assertEqual(r["authorization"],"BLOCKED")
    def test_candidate_filter_largest(self):
        rows=[{"path":"/tmp/a"},{"path":"/tmp/b"},{"path":"/tmp/c"}]
        self.assertEqual(field.candidate_page(rows,"",2),(rows[:2],3))
        self.assertEqual(field.candidate_page(rows,"/b"),([rows[1]],1))

    @patch("core.field_evidence.ev.target_report",return_value={"targets":[]})
    @patch("core.field_evidence.ev.compare_intent")
    def test_prior_identity_change_visible(self,compare,observe):
        with TemporaryDirectory() as d:
            p=Path(d); x=p/"model"; x.write_bytes(b"before")
            root={"path":str(p),"evidence":ev.tree_evidence(p)}
            intent={"kind":"CLEANUP_INTENT_REVIEW","mode":"custom","host_targets":[root]}
            x.write_bytes(b"changed after")
            compare.return_value={"host_targets":[{"path":str(p),"evidence":ev.tree_evidence(p)}],"blockers":[]}
            result=field.collect(intent,{},[str(x)])
            self.assertEqual(result["target_reviews"][0]["prior_identity_status"],"CHANGED")
            self.assertEqual(result["checks"]["selected_file_prior_identity"],"REVIEW_REQUIRED")
            self.assertFalse(result["execution_plan"])
if __name__=="__main__": unittest.main()
