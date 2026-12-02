"""Regression for field review findings; all paths are synthetic or temporary."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from analyzers import ple_analyzer as ple, storage_discovery as storage, conda_discovery as conda
from cleanup import cache_cleanup
from core import host_policy, policy, workbench, engine

class FieldReviewTests(unittest.TestCase):
    def test_mapping_false_positive_and_true_candidate(self):
        for name in ("nm-applet.mo","libswresample.so.4.12.100","nm-applet","simple-scan.mo"):
            self.assertFalse(ple.is_candidate({"inode":1,"path":"/tmp/"+name}))
        for name in ("a.ple","model.mmap","a.safetensors","ple_weights","weights.gguf (deleted)"):
            self.assertTrue(ple.is_candidate({"inode":1,"path":"/tmp/"+name}))
    def test_target_fd_coverage(self):
        with TemporaryDirectory() as d:
            self.assertEqual(ple.scan(Path(d))["fd_scan"],"NOT_RUN_NO_TARGET")
            self.assertFalse(ple.scan(Path(d))["complete"])
    def test_hf_blob_and_compile_cache(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            blob=p/"hub/models--org--model/blobs"/("a"*64)
            blob.parent.mkdir(parents=True); blob.write_bytes(b"model")
            cache=p/".vllm_cache"/"compile.bin"
            cache.parent.mkdir(); cache.write_bytes(b"cache")
            other=p/"simple.bin.txt"; other.touch()
            result=storage.scan([p])
            rows={x.get("path"):x["kind"] for x in result["candidates"]}
            self.assertEqual(rows[str(blob)],"FILE_CANDIDATE")
            self.assertEqual(rows[str(cache)],"CACHE_CANDIDATE")
            self.assertNotIn(str(other),rows)
            self.assertFalse(result["complete"])
    @patch("analyzers.conda_discovery.m.run",side_effect=FileNotFoundError(2,"not found","conda"))
    def test_conda_absent(self,run):
        result=conda.discover()
        self.assertEqual(result["status"],"NOT_AVAILABLE")
        self.assertEqual(result["authorization"],"BLOCKED")
        run.assert_called_once_with(["conda","info","--json"],True)
    @patch("analyzers.conda_discovery.m.run",side_effect=PermissionError("denied"))
    def test_conda_permission_error_not_hidden(self,run):
        with self.assertRaises(PermissionError):
            conda.discover()
    @patch("cleanup.cache_cleanup.m.run")
    def test_cache_discovery_not_allowlist(self,run):
        with TemporaryDirectory() as d:
            p=Path(d); run.return_value.stdout="512"
            for name in (".cache/huggingface/.vllm_cache",".cache/huggingface/xet",".cache/pip"):
                (p/name).mkdir(parents=True)
            rows={x["path"]:x["status"] for x in cache_cleanup.candidates(p)}
            self.assertEqual(rows[str(p/".cache/pip")],"REVIEW_REQUIRED")
            for name in (".cache/huggingface/.vllm_cache",".cache/huggingface/xet"):
                self.assertEqual(rows[str(p/name)],"OBSERVE_ONLY")
                self.assertNotIn(name,host_policy.CACHE_NAMES)
    def test_explicit_openwebui_protection(self):
        for details in ({"Name":"/open-webui"},{"RepoTags":["ghcr.io/open-webui/open-webui:main"]}):
            self.assertEqual(policy.protect("image","x",details,policy.load_config()),"PROTECTED")
    @patch("core.workbench.rp.save")
    @patch("core.workbench.planner.build")
    @patch("core.workbench.inventory.collect_docker")
    def test_multi_select(self,collect,build,save):
        collect.return_value={"status":"OBSERVED","resources":[
            {"kind":"image","target":i,"class":"REVIEW_REQUIRED"} for i in ("a","b")]}
        build.return_value={}
        for value in ("1,2","1 2"):
            with patch("builtins.input",side_effect=[value,"plan.json"]):
                workbench.image_plan({},"docker-only")
            build.assert_called_with("docker-only",[("image","a"),("image","b")],{})
        for value in (",","1,1","3"):
            with patch("builtins.input",side_effect=[value,"1","plan.json"]):
                workbench.image_plan({},"docker-only")
            build.assert_called_with("docker-only",[("image","a")],{})
    @patch("core.engine.m.run")
    def test_unsupported_apply_still_blocked(self,run):
        for mode,kind in (("custom","container"),("full","image"),("ple-only","image"),("keep-models","image")):
            with self.assertRaises(ValueError):
                engine.run_plan({"mode":mode,"docker":{"items":[{"kind":kind}]},"scope":"test"},{},
                                "unused",backup="unused",apply=True)
        run.assert_not_called()

if __name__=="__main__": unittest.main()
