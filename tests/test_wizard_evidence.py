import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
from core import wizard_evidence as ev,workbench
from analyzers import ple_analyzer

class WizardEvidenceTests(unittest.TestCase):
    def test_selection_retry(self):
        with patch("builtins.input",side_effect=["9","1,2"]):
            self.assertEqual(ev.choose(["a","b"],"select",str),["a","b"])
    def test_single_selection_contract(self):
        with patch("builtins.input",side_effect=["1,2","1, 2","1 2","1,1","1,","9","2"]) as ask, patch("builtins.print") as output:
            self.assertEqual(ev.choose(["a","b"],"Select report",str,single=True),["b"])
        self.assertEqual(ask.call_count,7)
        self.assertTrue(all("one listed number" in c.args[0] for c in ask.call_args_list))
        self.assertEqual(sum("exactly one listed number" in str(c.args) for c in output.call_args_list),6)

    def test_single_cancel_and_multi_selection(self):
        with patch("builtins.input",return_value=""):
            self.assertEqual(ev.choose(["a"],"Select report",str,single=True),[])
        rows=list(range(61))
        for value in ("1,2","1, 2","1 2"):
            with self.subTest(value=value), patch("builtins.input",return_value=value):
                self.assertEqual(ev.choose(rows,"Select files",str),[0,1])
        with patch("builtins.input",return_value=",".join(map(str,range(1,62)))):
            self.assertEqual(ev.choose(rows,"Select files",str),rows)

    def test_report_exclusive(self):
        with TemporaryDirectory() as d,patch("core.wizard_evidence.m.ROOT",Path(d)):
            a=ev.save_report("test",{"a":1}); b=ev.save_report("test",{"a":2})
            self.assertNotEqual(a,b)
            self.assertEqual(a.stat().st_mode&0o777,0o600)
    def test_tree_links_and_git(self):
        with TemporaryDirectory() as d:
            p=Path(d); root=p/"tree"; root.mkdir()
            a=root/"a"; a.write_bytes(b"hello"); os.link(a,p/"outside")
            (root/"link").symlink_to(p/"outside")
            (root/".git").mkdir(); (root/".git"/"secret").write_bytes(b"secret")
            r=ev.tree_evidence(root)
            self.assertEqual(r["unique_regular_files"],1)
            self.assertEqual(r["logical_bytes"],5)
            self.assertEqual(len(r["outside_link_candidates"]),1)
            self.assertEqual(len(r["symlinks"]),1)
            self.assertEqual(r["authorization"],"BLOCKED")
    def test_root_choices_mount_and_missing(self):
        with TemporaryDirectory() as d:
            p=Path(d); q=p/"Workspace/llm/repo/hf-cache"; q.mkdir(parents=True)
            rows=ev.root_choices(p,{"containers":[{"name":"ai","mounts":[{"Type":"bind","Source":str(q),"Destination":"/models"}]}]})
            row=next(r for r in rows if r["path"]==str(q))
            self.assertEqual(row["presence"],"PRESENT")
            self.assertEqual(len(row["provenance"]),2)
            self.assertTrue(any(r["presence"]=="MISSING" for r in rows))
    def test_race_not_absence(self):
        e=ple_analyzer.scan_error(1,"fd",FileNotFoundError(2,"missing"))
        self.assertEqual(e["kind"],"RACE_POSSIBLE")
    def test_intent_never_executable(self):
        r=ev.intent_review("custom",[],[],"discard",{})
        self.assertFalse(r["execution_plan"])
        self.assertEqual(r["authorization"],"BLOCKED")
        self.assertNotIn("docker",r)
    @patch("core.workbench.report")
    @patch("core.workbench.ev.venv_report",return_value={"candidates":[]})
    @patch("core.workbench.conda_discovery.discover",return_value={"status":"NOT_AVAILABLE"})
    def test_menu12_independent_python(self,conda,venv,report):
        workbench.dispatch("12",{})
        self.assertIn("python",report.call_args.args[1])
    @patch("core.workbench.report")
    @patch("core.workbench.ev.storage_report",return_value={"roots":[]})
    @patch("core.workbench.pick_roots",return_value=([{"path":"/missing","presence":"MISSING"}],{}))
    def test_missing_optional_not_scanned(self,pick,storage,report):
        workbench.dispatch("10",{})
        storage.assert_called_once_with([],{})
        self.assertEqual(report.call_args.args[1]["selected_roots"][0]["presence"],"MISSING")
    @patch("core.workbench.dispatch")
    def test_single_digit(self,dispatch):
        with patch("builtins.input",side_effect=["1","0"]): workbench.menu({})
        dispatch.assert_called_once_with("01",{})
    @patch("core.wizard_evidence.target_report",return_value={"authorization":"BLOCKED"})
    def test_mode_refreshes_targets(self,observe):
        prev={"authorization":"BLOCKED","targets":[{"path":"/tmp/model","evidence":{"status":"NOT_OBSERVED"}}]}
        result=ev.mode_report("ple-only",{},prev)
        observe.assert_called_once_with(["/tmp/model"])
        self.assertEqual(result["evidence_reuse"],"PATHS_ONLY_FRESH_OBSERVATION")
        self.assertEqual(result["authorization"],"BLOCKED")
        self.assertFalse(result["execution_plan"])
    def test_keep_mode_network_not_authorized(self):
        r=ev.mode_report("keep-models",{})
        self.assertEqual(r["preservation"]["networks"],"NO_DELETE_AUTHORIZATION")
    @patch("core.wizard_evidence.sd.scan")
    def test_invalid_root_not_scanned(self,scan):
        result=ev.storage_report(["relative"],{})
        scan.assert_not_called()
        self.assertEqual(result["roots"][0]["discovery"]["status"],"UNVERIFIED")
    def test_process_links_exact_cgroup_and_main_pid(self):
        cid="a"*64
        c={"target":cid,"pid":42,"running":True}
        for raw in ("0::/system.slice/docker-"+cid+".scope", "2:cpu:/docker/"+cid):
            row=ev.process_links(raw,[c],[],42)[0]
            self.assertEqual(row["observed_bases"],["MAIN_PID","EXACT_CGROUP_COMPONENT"])
            self.assertEqual(row["ownership"],"UNVERIFIED")
        self.assertEqual(ev.process_links("0::/docker/"+cid[:12],[c],[],43),[])
        self.assertEqual(ev.process_links("invalid/docker/"+cid,[c],[],43),[])
        self.assertEqual(ev.process_links("0::/docker/"+cid+"suffix",[c],[],43),[])
        self.assertEqual(ev.process_links("",[{**c,"running":False}],[],42),[])
        self.assertEqual(ev.process_links("",[{**c,"target":cid[:12]}],[],42),[])
        self.assertEqual(ev.process_links("",[c],[],42)[0]["observed_bases"],["MAIN_PID"])

    def test_process_links_ambiguous_candidates_not_attested(self):
        a="a"*64; b="b"*64
        rows=ev.process_links("0::/docker/"+a,[{"target":a},{"target":b,"pid":42,"running":True}],[],42)
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r["ownership"]=="UNVERIFIED" for r in rows))

    def test_process_identity_independent_reads(self):
        p=Path("/proc/42")
        with patch.object(ev.ns,"pid_start_time",return_value=123), patch.object(ev.os,"readlink",side_effect=["pid:[1]",PermissionError(13,"denied")]):
            row=ev.process_identity(p)
        self.assertEqual(row["start_time"],123)
        self.assertEqual(row["pid_namespace"],"pid:[1]")
        self.assertEqual(row["mount_namespace"]["status"],"UNVERIFIED")

    def test_runtime_container_recheck(self):
        cid="a"*64
        docker={"daemon":"d","status":"OBSERVED","resources":[{"kind":"container","target":cid,"pid":42,"running":True,"restarting":False}]}
        candidates=[{"links":[{"kind":"container","target":cid}]}]
        for state,expected in (({"Pid":42,"Running":True,"Restarting":False},"SNAPSHOT_MATCH_OBSERVED"),
                               ({"Pid":43,"Running":True,"Restarting":False},"DRIFT"),
                               ({"Pid":0,"Running":False,"Restarting":False},"DRIFT"),
                               ({},"UNVERIFIED")):
            with self.subTest(state=state), patch.object(ev.rp,"daemon_identity",return_value="d"), patch.object(ev.inventory,"details",return_value={"Id":cid,"State":state}):
                row=ev.recheck_runtime_containers(docker,candidates)
                self.assertEqual(row["containers"][cid]["status"],expected)
                self.assertEqual(row["containers"][cid]["ownership"],"UNVERIFIED")
        with patch.object(ev.rp,"daemon_identity",side_effect=["d","other"]), patch.object(ev.inventory,"details",return_value={"Id":cid,"State":{"Pid":42,"Running":True,"Restarting":False}}):
            row=ev.recheck_runtime_containers(docker,candidates)
            self.assertEqual(row["status"],"UNVERIFIED")
            self.assertEqual(row["containers"][cid]["status"],"UNVERIFIED")
        with patch.object(ev.rp,"daemon_identity",return_value="other"), patch.object(ev.inventory,"details") as inspect:
            self.assertEqual(ev.recheck_runtime_containers(docker,candidates)["status"],"UNVERIFIED")
            inspect.assert_not_called()

    def test_service_candidate_evidence(self):
        unit="example.service"
        group="/system.slice/"+unit
        details={"status":"OBSERVED","properties":{"Id":unit,"MainPID":"42","ControlGroup":group}}
        for raw in ("0::"+group,"0::"+group+"/child","2:name=systemd:"+group):
            self.assertEqual(ev.service_candidate_evidence(raw,42,unit,details)["observed_bases"],["MAIN_PID","CONTROL_GROUP"])
        for raw in ("0::"+group+"-other","2:cpu:"+group,"invalid:"+group):
            self.assertEqual(ev.service_candidate_evidence(raw,43,unit,details)["status"],"UNVERIFIED")
        self.assertEqual(ev.service_candidate_evidence("0::"+group,42,"other.service",details)["status"],"UNVERIFIED")
        self.assertEqual(ev.service_candidate_evidence("",42,unit,{"status":"UNVERIFIED"})["observed_bases"],[])

    def test_service_recheck_scope_cache(self):
        unit="example.service"
        rows=[{"pid":42,"cgroup":{"value":"0::/system.slice/"+unit},
               "links":[{"kind":"service","unit":unit,"scope":scope} for scope in ("system","user")]} for _ in range(2)]
        with patch.object(ev.sa,"unit_details",return_value={"status":"UNVERIFIED"}) as inspect:
            result=ev.recheck_runtime_services(rows)
        self.assertEqual(inspect.call_count,2)
        self.assertEqual(result["units_observed"],2)
        self.assertFalse(result["complete"])
        self.assertTrue(all(link["service_evidence"]["ownership"]=="UNVERIFIED" for row in rows for link in row["links"]))

    def test_process_identity_stability(self):
        first={"start_time":123,"pid_namespace":"pid:[1]","mount_namespace":"mnt:[2]"}
        self.assertTrue(ev.process_identity_stable(first,dict(first)))
        for field,value in (("start_time",124),("pid_namespace","pid:[3]"),("mount_namespace","mnt:[4]")):
            self.assertFalse(ev.process_identity_stable(first,{**first,field:value}))
        for value in (None,True,"123",-1,{"status":"UNVERIFIED"}):
            invalid={**first,"start_time":value}
            self.assertFalse(ev.process_identity_stable(invalid,invalid))
        partial={**first,"mount_namespace":{"status":"UNVERIFIED"}}
        self.assertFalse(ev.process_identity_stable(partial,partial))

if __name__=="__main__": unittest.main()
