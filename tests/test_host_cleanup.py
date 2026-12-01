import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from core.host_policy import directory,tree_identity
from cleanup import service_cleanup as s,host_cleanup as h
from recovery.settings_stage import stage

class HostTests(unittest.TestCase):
    def test_protected(self):
        with self.assertRaises(ValueError): directory("/etc","cache")
    @patch("core.host_policy.os.geteuid",return_value=1000)
    def test_arbitrary_cache(self,uid):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"documents").mkdir()
            with self.assertRaises(ValueError): directory(str(p/"documents"),"cache",p)
    @patch("cleanup.host_cleanup.directory")
    @patch("cleanup.host_cleanup.tree_identity",return_value=[1,2,3,"hash"])
    @patch("cleanup.host_cleanup.unused")
    def test_dry(self,unused,identity,folder):
        folder.return_value=Path("/tmp/example")
        h.quarantine("/tmp/example","cache")
        unused.assert_not_called()
    @patch("cleanup.service_cleanup.m.run")
    def test_service_protected(self,run):
        with self.assertRaises(ValueError): s.observe("system","ssh.service")
        run.assert_not_called()
    @patch("cleanup.service_cleanup.observe")
    @patch("cleanup.service_cleanup.m.run")
    def test_system_blocked(self,run,observe):
        row={"scope":"system","unit":"ollama.service","state":{"ActiveState":"active","UnitFileState":"enabled"}}
        observe.return_value=row
        with self.assertRaises(ValueError): s.change(row,apply=True)
        run.assert_not_called()
    def test_stage_protected(self):
        with self.assertRaises(ValueError): stage("/tmp","etc/shadow","/tmp/output")

if __name__=="__main__": unittest.main()
