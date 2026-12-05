"""Synthetic evidence and mock privileged command; no Docker mutation."""
import hashlib
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from core import wizard_evidence as ev,workbench,policy
from analyzers import ple_analyzer

class GateReviewTests(unittest.TestCase):
    def test_protection_provenance_no_secret(self):
        details={"Config":{"Image":"nvcr.io/nvidia/test","Labels":{"a":"private-docker-secret"}}}
        reasons=policy.protection_reasons("container","x",details,policy.load_config())
        self.assertIn("config_image",[r.get("source") for r in reasons])
        self.assertNotIn("private",json.dumps(reasons))
        self.assertEqual(policy.protect("container","x",details,policy.load_config()),"PROTECTED")
    def test_cross_root_dedup(self):
        with TemporaryDirectory() as d:
            p=Path(d); root=p/"root"; sub=root/"sub"; sub.mkdir(parents=True)
            a=sub/"model"; a.write_bytes(b"hello")
            os.link(a,p/"outside")
            first=ev.tree_evidence(root); second=ev.tree_evidence(sub)
            summary=ev.allocation_summary([first,second])
            self.assertEqual(summary["unique_files"],1)
            self.assertEqual(summary["observed_allocated_bytes"],first["allocated_bytes_unique"])
            self.assertEqual(summary["outside_link_possible_bytes"],first["allocated_bytes_unique"])
            self.assertTrue(summary["overlapping_roots"])
            self.assertEqual(summary["reclaimable_bytes"],"UNVERIFIED")
    def test_manual_checksum_not_recovery(self):
        with TemporaryDirectory() as d:
            p=Path(d); x=p/"inspect.json"; x.write_text("{}")
            (p/"SHA256SUMS").write_text(hashlib.sha256(x.read_bytes()).hexdigest()+"  inspect.json\n")
            self.assertEqual(ev.manual_backup_review(p)["status"],"CHECKSUMS_MATCH")
            self.assertEqual(ev.manual_backup_review(p)["recovery"],"UNVERIFIED")
            x.write_text("changed")
            self.assertEqual(ev.manual_backup_review(p)["status"],"CHECKSUM_MISMATCH")
            (p/"SHA256SUMS").write_text("a"*64+"  ../outside\n")
            with self.assertRaises(ValueError): ev.manual_backup_review(p)
    def test_intent_blockers(self):
        target={"kind":"image","target":"img","identity":"old","class":"REVIEW_REQUIRED"}
        live={"status":"OBSERVED","daemon":"d","resources":[{**target,"identity":"new","class":"PROTECTED"},
                {"kind":"container","target":"keep","image":"img"}]}
        r=ev.intent_review("docker-only",[target],[],"discard",{},live)
        self.assertEqual({b["reason"] for b in r["blockers"]},{"IDENTITY_DRIFT_OR_MISSING","PROTECTED","RETAINED_CONTAINER_DEPENDENCY","WRITER_AND_EXECUTION_CONTRACT_NOT_ACCEPTED"})
        self.assertFalse(r["execution_plan"])
    @patch("core.wizard_evidence.subprocess.run")
    def test_elevated_fixed_observe_only(self,run):
        run.return_value=SimpleNamespace(stdout=json.dumps({"effective_uid":0,"authorization":"BLOCKED","complete":False,"targets":[{"path":"/tmp/model"}]}))
        ev.elevated_target_report(["/tmp/model"])
        argv=run.call_args.args[0]
        self.assertEqual(argv[:3],["/usr/bin/sudo","--","/usr/bin/python3"])
        self.assertIn("namespace-observe",argv)
        self.assertNotIn("--apply",argv)
        with self.assertRaises(ValueError): ev.elevated_target_report(["/tmp/other"])
    def test_scan_coverage_not_complete(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"1").mkdir(); (p/"1/maps").write_text("")
            (p/"2").mkdir()
            for number in (1,2):
                (p/str(number)/"stat").write_text(f"{number} (fixture) S "+"0 "*18+f"{number} 0\n")
            result=ple_analyzer.scan(p)
            self.assertEqual(result["maps_pids_read"],1)
            self.assertEqual(result["pids_seen"],2)
            self.assertEqual(result["error_counts"],{"RACE_POSSIBLE":1})
            self.assertFalse(result["complete"])
    @patch("core.workbench.report")
    @patch("core.workbench.ev.backup_review",return_value={"authorization":"BLOCKED"})
    @patch("core.workbench.pick_backup",return_value="/tmp/backup")
    def test_b_menu_report(self,pick,backup,report):
        workbench.dispatch("B",{})
        backup.assert_called_once_with("/tmp/backup")
        report.assert_called_once_with("B-backup",{"authorization":"BLOCKED"})
    def test_network_blockers_distinct(self):
        from recovery.docker_recreate import network_contract
        base={"Name":"bridge","Driver":"bridge","Scope":"local"}
        self.assertIn("default network protected",network_contract(base)["blockers"])
        self.assertNotIn("attached container dependency",network_contract(base)["blockers"])
        both=network_contract({**base,"Containers":{"x":{}}})["blockers"]
        self.assertIn("default network protected",both)
        self.assertIn("attached container dependency",both)
    def test_additive_policy(self):
        config={"schema":1,"protected_targets":["old"]}
        self.assertEqual(ev.additive_policy(config,["new","old"])["protected_targets"],["new","old"])
        self.assertEqual(config["protected_targets"],["old"])
    def test_mount_overlap(self):
        containers=[{"kind":"container","target":"keep","class":"PROTECTED","running":True,
            "mounts":[{"Type":"bind","Source":"/home/user/models/sub","Destination":"/models"}]}]
        self.assertTrue(ev.host_dependencies("/home/user/models",containers,set())[0]["protected"])
        self.assertFalse(ev.host_dependencies("/home/user/models2",containers,set()))
    def test_exact_cgroup_links(self):
        target="a"*64
        containers=[{"target":target,"pid":22}]
        units=[("vllm.service","system")]
        links=ev.process_links("0::/system.slice/docker-"+target+".scope/vllm.service",containers,units,3)
        self.assertEqual({r["kind"] for r in links},{"container","service"})
        self.assertEqual(ev.process_links("0::/not-vllm.service",containers,units,3),[])
    def test_report_hash_and_tamper(self):
        with TemporaryDirectory() as d,patch("core.wizard_evidence.m.ROOT",Path(d)):
            p=ev.save_report("test",{"value":1})
            data,source=ev.load_report(p)
            self.assertEqual(data,{"value":1})
            self.assertEqual(source["integrity"],"LOCAL_HASH_MATCH")
            p.write_text('{"value":2}')
            with self.assertRaises(ValueError): ev.load_report(p)
    def test_discard_not_executable(self):
        r=ev.intent_review("custom",[],[],"discard",{})
        self.assertEqual(r["contract"]["kind"],"INTENTIONAL_DISCARD_NO_RECOVERY_CLAIM")
        self.assertEqual(r["contract"]["execution_status"],"BLOCKED")
        self.assertFalse(r["execution_plan"])
    def test_single_selection_retry(self):
        with patch("builtins.input",side_effect=["1,2","2"]):
            self.assertEqual(ev.choose(["a","b"],"one",str,single=True),["b"])
if __name__=="__main__": unittest.main()
