import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analyzers.namespace_analyzer import namespaces,observe
from cleanup.space_reclamation import compare_space,file_review
from analyzers.conda_discovery import discover
from types import SimpleNamespace

class HostEvidenceTests(unittest.TestCase):
    def test_namespace(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp); (p/"1/ns").mkdir(parents=True); (p/"2").mkdir()
            (p/"1/ns/pid").symlink_to("pid:[1]"); (p/"1/ns/mnt").symlink_to("mnt:[2]")
            for number in (1,2):
                (p/str(number)/"stat").write_text(f"{number} (fixture) S "+"0 "*18+"42 0\n")
                (p/str(number)/"status").write_text(f"NSpid: {number}\n")
            (p/"2/ns").mkdir()
            (p/"2/ns/pid").symlink_to("pid:[1]")
            result=namespaces(p)
            self.assertEqual(result["processes"][0]["mount_ns"],"mnt:[2]")
            self.assertEqual(len(result["errors"]),1)
            self.assertEqual(result["errors"][0]["source"],"mount_ns")
            self.assertEqual(result["pids_seen"],2)
            self.assertEqual(result["pids_read"],1)
            self.assertFalse(result["complete"])
    @patch("analyzers.namespace_analyzer.lsof_observation",return_value={"status":"NOT_OBSERVED","pids":[]})
    @patch("analyzers.namespace_analyzer.namespaces",return_value={})
    @patch("analyzers.namespace_analyzer.scan",return_value={"matches":[],"fd_matches":[]})
    @patch("analyzers.namespace_analyzer.docker_pids",return_value=[])
    def test_no_absence_authorization(self,docker,scan,ns,lsof):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"file"; p.touch()
            result=observe(p)
            self.assertEqual(result["status"],"NOT_OBSERVED")
            self.assertEqual(result["authorization"],"BLOCKED")
    def test_space_delta(self):
        a={"device":1,"available_bytes":10,"free_bytes":20}
        b={"device":1,"available_bytes":15,"free_bytes":25}
        self.assertEqual(compare_space(a,b)["available_delta_bytes"],5)
        with self.assertRaises(ValueError): compare_space(a,{**b,"device":2})
    @patch("cleanup.space_reclamation.candidate")
    @patch("cleanup.space_reclamation.verify")
    def test_wrong_backup(self,verify,candidate):
        candidate.return_value=(Path("/tmp/q"),Path("/tmp/original"),[1,2,3,4])
        verify.return_value={"entries":[{"coverage":"HOST_FILE","source":"/tmp/other"}]}
        with self.assertRaises(ValueError): file_review("unused","unused")
    @patch("analyzers.conda_discovery.m.run")
    def test_conda_protection(self,run):
        run.return_value=SimpleNamespace(stdout='{"root_prefix":"/base","active_prefix":"/active","envs":["/base","/active","/other"]}')
        self.assertEqual([x["status"] for x in discover()["environments"]],["PROTECTED","PROTECTED","REVIEW_REQUIRED"])
if __name__=="__main__": unittest.main()
