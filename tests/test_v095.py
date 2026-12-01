import unittest
from unittest.mock import patch
from recovery import network_trial,rootfs_trial
from backup.bind_inventory import collect
from core import backup_gate
import reset_plan as rp

def network():
    return {"Name":"test","Driver":"bridge","Scope":"local","IPAM":{"Driver":"default","Config":[{"Subnet":"172.30.0.0/24","Gateway":"172.30.0.1"}]}}
class DockerRecoveryTests(unittest.TestCase):
    def test_network_spec(self):
        self.assertEqual(network_trial.spec(network())["gateway"],"172.30.0.1")
    def test_network_attached(self):
        with self.assertRaises(ValueError): network_trial.spec({**network(),"Containers":{"c":{}}})
    def test_network_labels(self):
        with self.assertRaises(ValueError): network_trial.spec({**network(),"Labels":{"com.docker.compose.project":"x"}})
    def test_network_gateway(self):
        d=network(); d["IPAM"]["Config"][0]["Gateway"]="192.168.0.1"
        with self.assertRaises(ValueError): network_trial.spec(d)
    @patch("recovery.rootfs_trial.artifact")
    @patch("recovery.rootfs_trial.private_dir")
    @patch("recovery.rootfs_trial.verify")
    @patch("recovery.rootfs_trial.rp.daemon_identity",return_value="d")
    @patch("recovery.rootfs_trial.subprocess.run")
    def test_import_same_daemon(self,run,daemon,verify,directory,artifact):
        verify.return_value={"daemon":"d","entries":[{"coverage":"ROOTFS_EXPORT","file":"rootfs.tar"}]}
        with self.assertRaises(ValueError): rootfs_trial.trial("unused","unused",True)
        run.assert_not_called()
        artifact.assert_called_once_with(directory.return_value,"rootfs.tar")
    @patch("core.backup_gate.verify")
    def test_volume_still_blocked(self,verify):
        item={"kind":"volume","target":"v"}; plan={"docker":{"daemon":"d","items":[item]}}
        verify.return_value={"plan":rp.digest(plan),"daemon":"d","entries":[{"item":item,"coverage":"VOLUME_ARCHIVE"}]}
        with self.assertRaises(ValueError): backup_gate.check(plan,"unused")
if __name__=="__main__": unittest.main()
