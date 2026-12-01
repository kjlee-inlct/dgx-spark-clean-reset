import io
import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace
from backup.volume_archive import archive_inventory,helper_command
from core import engine,session
import reset_plan as rp

class ArchiveTests(unittest.TestCase):
    def archive(self,p,name="data",kind=tarfile.REGTYPE):
        with tarfile.open(p,"w") as t:
            x=tarfile.TarInfo(name); x.type=kind
            data=b"hello" if kind==tarfile.REGTYPE else b""
            x.size=len(data); t.addfile(x,io.BytesIO(data))
    def test_inventory(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"a.tar"; self.archive(p)
            self.assertEqual(archive_inventory(p)["data"]["size"],5)
    def test_traversal(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"a.tar"; self.archive(p,"../x")
            with self.assertRaises(ValueError): archive_inventory(p)
    def test_link(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"a.tar"; self.archive(p,"x",tarfile.SYMTYPE)
            with self.assertRaises(ValueError): archive_inventory(p)
    def test_helper(self):
        cmd=helper_command("sha256:"+"a"*64,"example",True)
        self.assertIn("none",cmd); self.assertIn("never",cmd)
        self.assertIn("type=volume,source=example,target=/data,readonly,volume-nocopy",cmd)

class EngineIntegration(unittest.TestCase):
    def scenario(self,fail=False):
        item={"kind":"image","target":"sha256:"+"a"*64,"identity":"x"}
        plan={"mode":"custom","docker":{"items":[item]},"scope":"test","manual_pending":[]}
        state=[{"kind":"image","target":item["target"]}]
        def inventory(*args):
            return {"status":"OBSERVED","resources":list(state)}
        def delete(cmd):
            if fail: raise RuntimeError("injected failure")
            state.clear()
        def snapshot():
            return {"docker":{k:([item["target"]] if k=="image" and state else []) for k in rp.KINDS},
                    "disk_free_bytes":10,"meminfo":{}}
        with TemporaryDirectory() as tmp:
            d=Path(tmp)/"session"
            with patch.object(engine,"backup_digest",return_value="settings"),patch.object(engine.backup_gate,"check",return_value="data"),patch.object(engine.planner,"validate",side_effect=inventory),patch.object(engine.m,"approve",return_value=True),patch.object(engine.m,"run",side_effect=delete) as run,patch.object(engine.rp,"snapshot",side_effect=snapshot),patch.object(engine.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout="PASS")):
                if fail:
                    with self.assertRaises(RuntimeError): engine.run_plan(plan,{},d,"backup",True,False,"data")
                    self.assertEqual([x["event"] for x in session.history(d)],["start","intent"])
                    with self.assertRaises(ValueError): engine.run_plan(plan,{},d,"backup",True,True,"data")
                    self.assertEqual(run.call_count,1)
                else:
                    engine.run_plan(plan,{},d,"backup",True,False,"data")
                    self.assertEqual(run.call_count,1)
                    self.assertEqual([x["event"] for x in session.history(d)],["start","intent","done","verified"])
                    report=rp.load(next(d.glob("report-*.json")))
                    self.assertTrue(report["selected_docker_removed"])
                    self.assertEqual(report["overall"],"NOT_CERTIFIED")
    def test_success(self): self.scenario()
    def test_failure_no_retry(self): self.scenario(True)
    def test_journal_corruption(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"journal.jsonl").write_text("{bad")
            with self.assertRaises(ValueError): session.history(p)
    def test_lock(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"session"
            with session.locked(p):
                with self.assertRaises(BlockingIOError):
                    with session.locked(p): pass

if __name__=="__main__": unittest.main()
