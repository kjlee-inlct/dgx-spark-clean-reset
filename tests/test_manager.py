import unittest
from unittest.mock import patch
import manager

class Safety(unittest.TestCase):
    def test_container(self):
        self.assertEqual(manager.docker_command("container","a"*64)[-2:],["rm","a"*64])
    def test_bad_targets(self):
        for kind,target in [("container","short"),("volume","--force"),("network","bridge"),("image","latest")]:
            with self.assertRaises(ValueError): manager.docker_command(kind,target)
    @patch("manager.run")
    def test_dry(self,run):
        manager.docker_remove("volume","example_data")
        run.assert_not_called()
    @patch("manager.run")
    def test_service(self,run):
        manager.service_plan("ollama.service")
        with self.assertRaises(ValueError): manager.service_plan("ssh.service",True)
        run.assert_not_called()
    def test_protected_file(self):
        with self.assertRaises(ValueError): manager.file_candidate("/etc/fstab","ple")
    @patch("manager.run")
    def test_full_plan(self,run):
        manager.overview(); manager.overview(True)
        run.assert_not_called()

if __name__=="__main__": unittest.main()
