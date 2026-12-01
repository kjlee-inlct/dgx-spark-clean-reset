import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from backup.model_tree import inventory
from backup.volume_archive import helper_command
from analyzers.storage_discovery import scan
from core import backup_gate

class PatchTests(unittest.TestCase):
    def test_restore_stdin(self):
        cmd=helper_command("sha256:"+"a"*64,"example",False)
        self.assertIn("-i",cmd)
        self.assertIn("type=volume,source=example,target=/data,volume-nocopy",cmd)
    def test_internal_link(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"blob").write_bytes(b"test"); (p/"link").symlink_to("blob")
            self.assertEqual(inventory(p)["link"]["target"],"blob")
    def test_external_link(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"link").symlink_to("/etc/passwd")
            with self.assertRaises(ValueError): inventory(p)
    def test_discovery(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/"x.ple").write_bytes(b"test")
            result=scan([p])
            self.assertTrue(any(x.get("bytes")==4 for x in result["candidates"]))
            self.assertFalse(result["complete"])
    def test_discovery_limit(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            for n in ("a.ple","b.ple"): (p/n).touch()
            self.assertTrue(scan([p],1)["truncated"])

if __name__=="__main__": unittest.main()
