import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from cleanup import file_reclaim as f,cache_purge as c
from core import session

class ReclaimTests(unittest.TestCase):
    def test_extension(self):
        self.assertEqual(f.category(Path("test.ple")),"ple")
        self.assertEqual(f.category(Path("test.gguf")),"model")
        with self.assertRaises(ValueError): f.category(Path("test.bin"))
    @patch("cleanup.file_reclaim.scan",return_value={"matches":[{}],"fd_matches":[]})
    @patch("cleanup.file_reclaim.subprocess.run")
    def test_mapping_block(self,run,scan):
        with self.assertRaises(ValueError): f.usage(Path("/tmp/test"))
        run.assert_not_called()
    @patch("cleanup.file_reclaim.source_check")
    @patch("cleanup.file_reclaim.m.approve")
    def test_dry_no_delete(self,approve,check):
        with TemporaryDirectory() as d:
            p=Path(d)/"test.ple"; p.write_bytes(b"data")
            check.return_value=(p,p,[1,2,4,0],"hash")
            self.assertEqual(f.execute(str(p),"backup","unused","purge")["status"],"PLAN_ONLY")
            self.assertEqual(p.read_bytes(),b"data")
            approve.assert_not_called()
    @patch("cleanup.cache_purge.validate")
    @patch("cleanup.cache_purge.m.approve")
    def test_cache_dry(self,approve,validate):
        validate.return_value=(Path("/tmp/cache"),[] ,{"allocated_bytes_estimate":4})
        c.purge("/tmp/cache","unused")
        approve.assert_not_called()
    def test_session_reuse(self):
        with TemporaryDirectory() as d:
            p=Path(d); session.record(p,"intent")
            with self.assertRaises(ValueError): f.journal_guard(p,Path("/tmp/other"))
    @patch("cleanup.file_reclaim.source_check")
    @patch("cleanup.file_reclaim.usage",return_value={"global_quiescence":"NOT_CERTIFIED"})
    @patch("cleanup.file_reclaim.m.approve",return_value=True)
    def test_real_temp_unlink(self,approve,usage,check):
        with TemporaryDirectory() as d:
            root=Path(d); p=root/"test.ple"; p.write_bytes(b"data")
            s=p.stat()
            check.return_value=(p,p,[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns],"hash")
            report=f.execute(str(p),"backup",root/"session","purge",True)
            self.assertFalse(p.exists())
            self.assertEqual(report["status"],"COMPLETED")
            self.assertEqual([x["event"] for x in session.history(root/"session")],["intent","done"])
    @patch("cleanup.file_reclaim.source_check")
    @patch("cleanup.file_reclaim.usage",return_value={})
    @patch("cleanup.file_reclaim.m.approve",return_value=True)
    def test_drift_prevents_unlink(self,approve,usage,check):
        with TemporaryDirectory() as d:
            root=Path(d); p=root/"test.ple"; p.write_bytes(b"data")
            check.side_effect=[(p,p,[1,2,4,0],"hash"),(p,p,[1,2,4,1],"hash")]
            with self.assertRaises(ValueError): f.execute(str(p),"backup",root/"session","purge",True)
            self.assertTrue(p.exists())
    @patch("cleanup.cache_purge.validate")
    @patch("cleanup.cache_purge.unused")
    @patch("cleanup.cache_purge.rp.daemon_identity",return_value="d")
    @patch("cleanup.cache_purge.m.run")
    @patch("cleanup.cache_purge.m.approve",return_value=True)
    def test_real_temp_cache_delete(self,approve,run,daemon,unused,validate):
        with TemporaryDirectory() as d:
            root=Path(d); p=root/"cache"; p.mkdir(); (p/"file").write_bytes(b"data")
            run.return_value.stdout=""
            validate.return_value=(p,[1],{"allocated_bytes_estimate":4})
            c.purge(str(p),root/"session",True)
            self.assertFalse(p.exists())
            self.assertEqual([x["event"] for x in session.history(root/"session")],["intent","done"])
if __name__=="__main__": unittest.main()
