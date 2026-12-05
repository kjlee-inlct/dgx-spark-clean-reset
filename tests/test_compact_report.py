"""Synthetic WP1-C compact persistence tests; no real host or Docker observation."""
import copy
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from core import compact_report as cr, wizard_evidence as ev
import reset_plan as rp

def batch(uid):
    errors=[{"pid":i,"source":"maps","kind":"PERMISSION" if uid else "RACE_POSSIBLE"} for i in range(1,81)]
    processes=[{"pid":i,"pid_ns":"pid:[1]","mount_ns":"mnt:[2]","stable":True} for i in range(1,81)]
    shared={"errors":errors,"pid_observations":processes,"pid_set_before":list(range(1,81)),
            "pid_set_after":list(range(1,80)),"pids_added":[],"pids_removed":[80]}
    targets=[]
    for i in range(61):
        path=f"/fixture/model-{i}"
        evidence={"status":"UNVERIFIED","identity":[1,i,100,42],
                  "mapping":{**shared,"matches":[],"fd_matches":[],"target":path},
                  "namespaces":{"processes":processes,"errors":errors,"complete":False},
                  "containers":{"status":"OBSERVED","value":[{"id":"a"*64,"pid":1,"mounts":[]}]},
                  "lsof":{"status":"NOT_RUN","pids":[]},"complete":False,"authorization":"BLOCKED"}
        targets.append({"path":path,"evidence":evidence})
    return {"targets":targets,"effective_uid":uid,"scope":"visible PID namespace",
            "complete":False,"authorization":"BLOCKED"}

def fixture():
    return {"kind":"FIELD_EVIDENCE_REVIEW","authorization":"BLOCKED","execution_plan":False,
            "ordinary":batch(1001),"privileged":batch(0),"intent_digest":"fixture",
            "checks":{"global_writer_fence":"UNVERIFIED"}}

class CompactReportTests(unittest.TestCase):
    def test_61_target_roundtrip_and_bytes(self):
        doc=fixture()
        with TemporaryDirectory() as d, patch.object(ev.m,"ROOT",Path(d)):
            legacy=Path(d)/"legacy.json"
            rp.save(legacy,doc)
            saved=ev.save_report("fixture",doc)
            raw=saved.read_bytes()
            self.assertTrue(cr.is_compact(json.loads(raw)))
            print(f"WP1C_BYTES legacy={legacy.stat().st_size} compact={len(raw)}")
            self.assertLess(len(raw),legacy.stat().st_size)
            restored,meta=ev.load_report(saved)
            self.assertEqual(restored,doc)
            self.assertEqual(rp.digest(restored),rp.digest(doc))
            self.assertEqual(ev.summarize(restored),ev.summarize(doc))
            self.assertEqual(meta["file_sha256"],hashlib.sha256(raw).hexdigest())
            self.assertEqual(meta["integrity"],"LOCAL_HASH_MATCH")
            self.assertEqual(saved.stat().st_mode&0o777,0o600)
            self.assertEqual(saved.with_suffix(".json.sha256").stat().st_mode&0o777,0o600)
            self.assertEqual(ev.load_report(legacy)[1]["integrity"],"NO_RECORDED_HASH")
            self.assertEqual(ev.load_report(legacy)[0],doc)
            self.assertNotEqual(saved,ev.save_report("fixture",doc))

    def test_scope_isolation_and_independent_objects(self):
        doc=fixture()
        packed=cr.compact(doc)
        self.assertEqual(set(packed["shared"]),{"ordinary","privileged"})
        result=cr.resolve(packed)
        rows=result["ordinary"]["targets"]
        rows[0]["evidence"]["mapping"]["errors"].clear()
        self.assertTrue(rows[1]["evidence"]["mapping"]["errors"])
        self.assertTrue(result["privileged"]["targets"][0]["evidence"]["mapping"]["errors"])
        self.assertTrue(doc["ordinary"]["targets"][0]["evidence"]["mapping"]["errors"])

    def test_root_and_mode_paths(self):
        root=batch(1001)
        self.assertEqual(cr.resolve(cr.compact(root)),root)
        mode={"review_mode":"ple-only","authorization":"BLOCKED","execution_plan":False,
              "target_observations":root,"privileged_target_observations":batch(0)}
        result=cr.resolve(cr.compact(mode))
        with patch.object(ev,"target_report",return_value={"fixture":True}) as fresh:
            review=ev.mode_report("ple-only",{},result["target_observations"])
        fresh.assert_called_once_with([r["path"] for r in root["targets"]])
        self.assertFalse(review["execution_plan"])

    def test_corruption(self):
        packed=cr.compact(fixture())
        def slot(doc):
            return doc["document"]["ordinary"]["targets"][0]["evidence"]
        def ref(doc):
            return slot(doc)["namespaces"]["$ref"]
        cases=[]
        x=copy.deepcopy(packed); x[cr.MARKER]=2; cases.append(x)
        x=copy.deepcopy(packed); del x["shared"]["ordinary"][ref(x)]; cases.append(x)
        x=copy.deepcopy(packed); slot(x)["namespaces"]={"$ref":"privileged:namespaces:0"}; cases.append(x)
        x=copy.deepcopy(packed); slot(x)["namespaces"]={"$ref":"ordinary:containers:0"}; cases.append(x)
        x=copy.deepcopy(packed); del slot(x)["namespaces"]; cases.append(x)
        x=copy.deepcopy(packed); x["shared"]["ordinary"][ref(x)]["value"]["errors"]=[]; cases.append(x)
        x=copy.deepcopy(packed); x["shared"]["ordinary"][ref(x)]["value"]=[]; cases.append(x)
        x=copy.deepcopy(packed); x["shared"]["ordinary"]["orphan"]={"field":"namespaces","value":{}}; cases.append(x)
        for i,case in enumerate(cases):
            with self.subTest(case=i),self.assertRaises(ValueError):
                cr.resolve(case)

    def test_hash_before_decode_and_required_sidecar(self):
        with TemporaryDirectory() as d,patch.object(ev.m,"ROOT",Path(d)):
            p=ev.save_report("fixture",batch(1001))
            side=p.with_suffix(".json.sha256")
            original=p.read_bytes()
            p.write_bytes(b"not json")
            with patch.object(cr,"strict_json") as decode:
                with self.assertRaisesRegex(ValueError,"checksum mismatch"): ev.load_report(p)
                decode.assert_not_called()
            p.write_bytes(original); side.unlink()
            with self.assertRaisesRegex(ValueError,"requires checksum"): ev.load_report(p)

    def test_legacy_plans_and_missing_values(self):
        for doc in ({"kind":"CLEANUP_INTENT_REVIEW","authorization":"BLOCKED","execution_plan":False},
                    {"schema":1,"docker":{"items":[]},"scope":"custom"},[1,2]):
            self.assertEqual(cr.compact(doc),doc)
            self.assertEqual(cr.resolve(doc),doc)
        doc=batch(1001)
        del doc["targets"][0]["evidence"]["mapping"]["errors"]
        doc["targets"][1]["evidence"]["mapping"]["errors"]=None
        doc["targets"][2]["evidence"]["mapping"]["errors"]=[]
        self.assertEqual(cr.resolve(cr.compact(doc)),doc)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            cr.strict_json(b'{"x":1,"x":2}')
