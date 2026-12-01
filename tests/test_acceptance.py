import unittest
from unittest.mock import patch
from acceptance import runner,image_trial

class AcceptanceTests(unittest.TestCase):
    def baseline(self,boot="a"):
        return {"schema":1,"checks":{"machine_id_hash":{"status":"OBSERVED","value":"host"},
            "boot_id":{"status":"OBSERVED","value":boot},"gpu":{"status":"OBSERVED","value":"gpu"}}}
    def test_reboot(self):
        r=runner.compare(self.baseline(),self.baseline("b"))
        self.assertEqual(r["reboot"],"OBSERVED")
        self.assertEqual(r["comparison"]["gpu"],"UNCHANGED")
        self.assertEqual(r["comparison"]["cuda"],"UNVERIFIED")
        self.assertEqual(r["overall"],"NOT_CERTIFIED")
    def test_wrong_host(self):
        b=self.baseline(); b["checks"]["machine_id_hash"]["value"]="different"
        with self.assertRaises(ValueError): runner.compare(self.baseline(),b)
    def test_missing_identity(self):
        with self.assertRaises(ValueError): runner.compare({"schema":1,"checks":{}},self.baseline())
    def test_observation_error(self):
        def fail(): raise OSError("missing")
        self.assertEqual(runner.observed(fail)["status"],"UNVERIFIED")
    @patch("acceptance.image_trial.private_dir")
    @patch("acceptance.image_trial.verify")
    @patch("acceptance.image_trial.rp.daemon_identity",return_value="same")
    @patch("acceptance.image_trial.m.run")
    def test_same_daemon_blocked(self,run,daemon,verify,directory):
        verify.return_value={"daemon":"same","entries":[{"coverage":"IMAGE_ARCHIVE"}]}
        with self.assertRaises(ValueError): image_trial.trial("unused",0,"unused",True)
        run.assert_not_called()

if __name__=="__main__": unittest.main()
