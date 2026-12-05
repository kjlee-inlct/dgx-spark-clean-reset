"""Wizard integration flows with temporary reports and fake Docker. No real privileged commands."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from core import inventory,workbench,wizard_evidence as ev
from core.policy import load_config

class WizardMenuFlowTests(unittest.TestCase):
    def test_storage_to_namespace_flow(self):
        with TemporaryDirectory() as d:
            root=Path(d); storage=root/"models--org--model/blobs"
            storage.mkdir(parents=True); blob=storage/("a"*64); blob.write_bytes(b"model")
            docker={"status":"OBSERVED","containers":[]}
            fake={"path":str(root/"models--org--model"),"presence":"PRESENT","provenance":["fake bind"]}
            with patch("core.wizard_evidence.m.ROOT",root),patch("core.workbench.sa.docker",return_value=docker),patch("core.workbench.ev.root_choices",return_value=[fake]),patch("builtins.input",side_effect=["1","","n"]):
                workbench.dispatch("10",load_config())
            reports=root/"reports"
            saved=next(reports.glob("10-storage-*.json"))
            doc,meta=ev.load_report(saved)
            self.assertEqual(meta["integrity"],"LOCAL_HASH_MATCH")
            self.assertEqual(doc["allocation"]["unique_files"],1)
            self.assertEqual(doc["roots"][0]["discovery"]["candidates"][-1]["path"],str(blob))
            evidence={"status":"NOT_OBSERVED","mapping":{"matches":[],"fd_matches":[]},"complete":False,"authorization":"BLOCKED"}
            privileged={"effective_uid":0,"authorization":"BLOCKED","complete":False,"targets":[{"path":str(blob),"evidence":evidence}]}
            with patch("core.wizard_evidence.m.ROOT",root),patch("core.wizard_evidence.ns.observe",return_value=evidence) as observe,patch("core.wizard_evidence.elevated_target_report",return_value=privileged) as elevate,patch("core.workbench.os.geteuid",return_value=1000),patch("builtins.input",side_effect=["report","1","1","n","OBSERVE","n"]):
                workbench.dispatch("09",load_config())
            observe.assert_called_once_with(str(blob))
            elevate.assert_called_once_with([str(blob)])
            p=next(reports.glob("09-namespace-privileged-*.json"))
            result,meta=ev.load_report(p)
            self.assertEqual(result["authorization"],"BLOCKED")
            self.assertEqual(meta["integrity"],"LOCAL_HASH_MATCH")

    def test_intent_to_gate_review(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            selected={"kind":"container","target":"fake","identity":"a","class":"REVIEW_REQUIRED","running":False,"restarting":False}
            live={"status":"OBSERVED","daemon":"fake-daemon","resources":[selected]}
            config=load_config()
            with patch("core.wizard_evidence.m.ROOT",root),patch("core.workbench.pick_docker",return_value=[selected]),patch("core.workbench.inventory.collect_docker",return_value=live),patch("builtins.input",side_effect=["intent","discard","n"]),patch("core.engine.m.docker_command") as command:
                workbench.dispatch("15",config)
            command.assert_not_called()
            saved=next((root/"reports").glob("15-intent-*.json"))
            doc,_=ev.load_report(saved)
            self.assertEqual(doc["contract"]["kind"],"INTENTIONAL_DISCARD_NO_RECOVERY_CLAIM")
            self.assertFalse(doc["execution_plan"])
            with patch("core.wizard_evidence.m.ROOT",root),patch("core.workbench.inventory.collect_docker",return_value=live),patch("core.workbench.pick_local_report",return_value=saved),patch("builtins.input",side_effect=["plan","n"]),patch("core.engine.m.docker_command") as command:
                workbench.dispatch("V",config)
            command.assert_not_called()
            review,_=ev.load_report(next((root/"reports").glob("V-intent-*.json")))
            self.assertTrue(review["daemon_match"])
            self.assertEqual(review["authorization"],"BLOCKED")

    def test_fake_docker_protected_dependencies(self):
        c="c"*64; image="sha256:"+"a"*64; net="b"*64
        details={
            ("container",c):{"Id":c,"Name":"/open-webui","Image":image,"State":{"Running":True,"Restarting":False},
                "Mounts":[{"Type":"volume","Name":"keep_data"}],"NetworkSettings":{"Networks":{"keep_network":{}}}},
            ("image",image):{"Id":image,"RepoTags":[]},
            ("network",net):{"Id":net,"Name":"keep_network","Containers":{}},
            ("volume","keep_data"):{"Name":"keep_data"}
        }
        lists={kind:[kind] for kind in ("container","image","network","volume")}
        def run(args,capture):
            kind=args[-1]
            return SimpleNamespace(stdout="\n".join(target for k,target in details if k==kind))
        with patch("core.inventory.rp.LISTS",lists),patch("core.inventory.rp.daemon_identity",return_value="daemon"),patch("core.inventory.m.run",side_effect=run),patch("core.inventory.details",side_effect=lambda kind,target:details[(kind,target)]):
            result=inventory.collect_docker(load_config())
        self.assertEqual(result["status"],"OBSERVED")
        self.assertTrue(all(x["class"]=="PROTECTED" for x in result["resources"]))
        self.assertTrue(all(x["identity"] for x in result["resources"]))

if __name__=="__main__": unittest.main()
