import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import reset_plan as rp
from core import restore_evidence as ev,backup_gate
from recovery.docker_recreate import container_contract,network_contract
from backup import volume_drift as vd

class EvidenceTests(unittest.TestCase):
    def test_image_binding(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp); row={"item":{"target":"image"},"sha256":"archive"}
            manifest={"daemon":"source","entries":[row]}
            report={"schema":1,"status":"OBSERVED_IMAGE_LOAD","source_daemon":"source","test_daemon":"test",
                    "image":"image","archive_sha256":"archive","manifest_sha256":rp.digest(manifest)}
            rp.save(d/"image-trial-0000.json",report)
            self.assertEqual(ev.image_evidence(d,manifest,row,0),rp.digest(report))
            with self.assertRaises(ValueError): ev.image_evidence(d,manifest,{**row,"sha256":"different"},0)
    def test_same_daemon(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp); row={"item":{"target":"image"},"sha256":"archive"}; manifest={"daemon":"source"}
            rp.save(d/"image-trial-0000.json",{"schema":1,"status":"OBSERVED_IMAGE_LOAD","source_daemon":"source","test_daemon":"source",
                    "image":"image","archive_sha256":"archive","manifest_sha256":rp.digest(manifest)})
            with self.assertRaises(ValueError): ev.image_evidence(d,manifest,row,0)
    def test_volume_binding(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp); row={"sha256":"a","inventory_digest":"b"}; manifest={"daemon":"d","volume":"original"}
            report={"schema":1,"status":"OBSERVED_ROUNDTRIP","source_daemon":"d","source_volume":"original",
                    "daemon":"d","volume":"clean-reset-trial-test","archive_sha256":"a","inventory_digest":"b","manifest_sha256":rp.digest(manifest)}
            rp.save(d/"trial.json",report)
            self.assertEqual(ev.volume_evidence(d,manifest,row,"trial.json"),rp.digest(report))
            with self.assertRaises(ValueError): ev.volume_evidence(d,{**manifest,"volume":"other"},row,"trial.json")
    @patch("backup.volume_drift.private_dir")
    @patch("backup.volume_drift.verify")
    @patch("backup.volume_drift.volume_evidence")
    @patch("backup.volume_drift.va.helper_id")
    @patch("backup.volume_drift.rp.daemon_identity",return_value="d")
    @patch("backup.volume_drift.va.volume_info",return_value={})
    @patch("backup.volume_drift.va.capture")
    def test_dry_no_helper(self,capture,info,daemon,helper,evidence,verify,directory):
        verify.return_value={"daemon":"d","volume":"v","helper":"i","entries":[{"coverage":"VOLUME_ARCHIVE"}]}
        vd.compare("unused","trial.json")
        capture.assert_not_called()
    def test_container_mount_block(self):
        self.assertIn("mount data",container_contract({"Mounts":[{}],"State":{"Running":False}})["blockers"])
    def test_network_default_block(self):
        self.assertEqual(network_contract({"Name":"bridge","Driver":"bridge","Scope":"local"})["status"],"BLOCKED")
if __name__=="__main__": unittest.main()
