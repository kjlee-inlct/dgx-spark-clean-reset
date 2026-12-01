import hashlib
import io
import json
import tarfile
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from backup import data_backup as b
from core import backup_gate as g
import reset_plan as rp

class BackupTests(unittest.TestCase):
    def test_image_archive(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"image.tar"
            config=b'{"architecture":"arm64"}'
            target="sha256:"+hashlib.sha256(config).hexdigest()
            manifest=json.dumps([{"Config":"config.json","Layers":["layer.tar"]}]).encode()
            with tarfile.open(p,"w") as t:
                for name,data in [("config.json",config),("manifest.json",manifest),("layer.tar",b"layer")]:
                    info=tarfile.TarInfo(name); info.size=len(data); t.addfile(info,io.BytesIO(data))
            self.assertTrue(b.image_identity(p,target))
            with self.assertRaises(ValueError): b.image_identity(p,"sha256:"+"0"*64)
    def test_corruption(self):
        with TemporaryDirectory() as d:
            p=Path(d); f=p/"data.bin"; f.write_bytes(b"data"); f.chmod(0o600)
            rp.save(p/"manifest.json",{"schema":1,"entries":[b.entry(f,coverage="HOST_FILE")]})
            b.verify(p)
            f.write_bytes(b"oops")
            with self.assertRaises(ValueError): b.verify(p)
    def test_artifact_traversal(self):
        with self.assertRaises(ValueError): b.artifact(Path("/tmp"),"../secret")
    @patch("core.backup_gate.verify")
    def test_metadata_blocked(self,verify):
        item={"kind":"volume","target":"v"}
        plan={"docker":{"daemon":"d","items":[item]}}
        verify.return_value={"plan":rp.digest(plan),"daemon":"d","entries":[{"item":item,"coverage":"METADATA_ONLY"}]}
        with self.assertRaises(ValueError): g.check(plan,"unused")
    @patch("core.backup_gate.verify")
    def test_image_gate(self,verify):
        item={"kind":"image","target":"i"}
        plan={"docker":{"daemon":"d","items":[item]}}
        verify.return_value={"plan":rp.digest(plan),"daemon":"d","entries":[{"item":item,"coverage":"IMAGE_ARCHIVE"}]}
        with patch("core.backup_gate.image_evidence",return_value="trial"):
            self.assertEqual(g.check(plan,"unused"),rp.digest({"manifest":verify.return_value,"restore_evidence":["trial"]}))
        verify.return_value["daemon"]="other"
        with self.assertRaises(ValueError): g.check(plan,"unused")
    @patch("core.engine.backup_digest",return_value="hash")
    @patch("core.engine.m.run")
    def test_missing_data_backup(self,run,settings):
        from core.engine import run_plan
        with self.assertRaises(ValueError):
            run_plan({"docker":{"items":[]},"scope":"test"},{},"unused","backup",True)
        run.assert_not_called()

if __name__=="__main__": unittest.main()
