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
if __name__=="__main__": unittest.main()
