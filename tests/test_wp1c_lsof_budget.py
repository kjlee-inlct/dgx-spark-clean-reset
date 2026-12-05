"""WP1-C deterministic LSOF regression; no real proc, Docker or subprocess."""
import subprocess
from core import field_evidence as field
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from analyzers import namespace_analyzer as ns

class LsofBudgetTests(unittest.TestCase):
    def batch(self, count=3, budget=120, step=60, positive=False, drift=False):
        paths=[f"/tmp/wp1c-fixture-{i}" for i in range(count)]
        identity=[1,2,3,4]
        rows={p:{"mapping":{"matches":[{"pid":7}] if positive else [],"fd_matches":[]},
                 "identity":identity,"identity_after":identity,
                 "identity_status":"MATCHED","identity_error":None} for p in paths}
        clock=[0]
        def run(*args, **kwargs):
            clock[0]+=min(step,kwargs["timeout"])
            return SimpleNamespace(stdout="",stderr="",returncode=1)
        with patch.object(ns,"scan_many",return_value={"targets":rows,"invalid":{},"shared_scan":{}}), \
             patch.object(ns,"namespaces",return_value={"complete":False}), \
             patch.object(ns,"docker_pids",return_value=[]), \
             patch.object(ns,"file_identity",return_value=[1,2,3,5] if drift else identity), \
             patch.object(ns.time,"monotonic",side_effect=lambda:clock[0]), \
             patch.object(ns.subprocess,"run",side_effect=run) as runner:
            result=ns.observe_many(paths,budget)
        self.assertEqual([r["path"] for r in result["targets"]],paths)
        self.assertFalse(result["complete"])
        self.assertEqual(result["authorization"],"BLOCKED")
        return result,[c.kwargs["timeout"] for c in runner.call_args_list]

    def test_cap_and_exhaustion(self):
        result,calls=self.batch(budget=180)
        self.assertEqual(calls,[60,60])
        self.assertEqual(result["observation_coverage"]["lsof_budget_seconds"],120)
        self.assertEqual(result["observation_coverage"]["lsof_status_counts"],{"NOT_OBSERVED":2,"NOT_RUN":1})
        self.assertEqual(result["targets"][2]["evidence"]["status"],"UNVERIFIED")

    def test_remaining(self):
        result,calls=self.batch(budget=75)
        self.assertEqual(calls,[60,15])
        self.assertEqual(result["observation_coverage"]["lsof_phase_elapsed_seconds"],75)

    def test_zero_and_61_targets(self):
        result,calls=self.batch(count=61,budget=0)
        self.assertEqual(calls,[])
        self.assertEqual(result["observation_coverage"]["lsof_status_counts"],{"NOT_RUN":61})
        self.assertEqual(result["observation_coverage"]["selected_paths"],61)

    def test_61_with_budget(self):
        result,calls=self.batch(count=61,budget=120,step=2)
        self.assertEqual(len(calls),60)
        self.assertEqual(calls[-1],2)
        self.assertEqual(result["observation_coverage"]["status_counts"],{"NOT_OBSERVED":60,"UNVERIFIED":1})

    def test_invalid_budget_before_observation(self):
        with patch.object(ns,"scan_many") as scan, patch.object(ns,"namespaces") as scope, patch.object(ns,"docker_pids") as docker:
            for value in (-1,float("nan"),float("inf"),float("-inf"),"120",True,None):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    ns.observe_many([],value)
            for mock in (scan,scope,docker): mock.assert_not_called()

    def test_timeout_partial_pid(self):
        exc=subprocess.TimeoutExpired("lsof",1,output=b"123\n456",stderr=b"warning")
        with patch.object(ns.subprocess,"run",side_effect=exc):
            result=ns.lsof_observation("/tmp/fixture",1)
        self.assertEqual(result["status"],"TIMEOUT")
        self.assertEqual(result["pids"],[123])
        self.assertEqual(result["partial_stdout"],"123\n456")
        self.assertEqual(result["stderr"],"warning")
        self.assertFalse(result["complete"])
        self.assertEqual(ns.observation_status({"matches":[],"fd_matches":[]},result),"IN_USE_OBSERVED")

    def test_timeout_no_output(self):
        with patch.object(ns.subprocess,"run",side_effect=subprocess.TimeoutExpired("lsof",1)):
            result=ns.lsof_observation("/tmp/fixture",1)
        self.assertEqual(result["status"],"TIMEOUT")
        self.assertEqual(result["pids"],[])
        self.assertEqual(ns.observation_status({"matches":[],"fd_matches":[]},result),"UNVERIFIED")

    def test_status_matrix(self):
        for status in ("TIMEOUT","NOT_RUN","PARTIAL","UNVERIFIED","NOT_OBSERVED"):
            for maps,fd,pids in (([],[],[]),([1],[],[]),([],[1],[]),([],[],[1])):
                with self.subTest(status=status,maps=maps,fd=fd,pids=pids):
                    expected="IN_USE_OBSERVED" if maps or fd or pids else ("NOT_OBSERVED" if status=="NOT_OBSERVED" else "UNVERIFIED")
                    self.assertEqual(ns.observation_status({"matches":maps,"fd_matches":fd},{"status":status,"pids":pids}),expected)

    def test_positive_and_drift(self):
        result,_=self.batch(budget=0,positive=True)
        self.assertEqual(result["observation_coverage"]["status_counts"],{"IN_USE_OBSERVED":3})
        result,_=self.batch(budget=0,positive=True,drift=True)
        self.assertEqual(result["observation_coverage"]["status_counts"],{"TARGET_DRIFT":3})
        self.assertEqual(result["observation_coverage"]["target_identity_drift_count"],3)

    def test_no_subprocess_on_zero(self):
        with patch.object(ns.subprocess,"run") as runner:
            result=ns.lsof_observation("/tmp/fixture",0)
        runner.assert_not_called()
        self.assertEqual(result["status"],"NOT_RUN")

    def test_duplicate_selection_coverage(self):
        path="/tmp/wp1c-duplicate"
        identity=[1,2,3,4]
        row={"mapping":{"matches":[],"fd_matches":[]},"identity":identity,
             "identity_after":identity,"identity_status":"MATCHED","identity_error":None}
        with patch.object(ns,"scan_many",return_value={"targets":{path:row},"invalid":{},"shared_scan":{}}), \
             patch.object(ns,"namespaces",return_value={"complete":False}), \
             patch.object(ns,"docker_pids",return_value=[]), \
             patch.object(ns,"file_identity",return_value=identity), \
             patch.object(ns.subprocess,"run") as runner:
            result=ns.observe_many(iter([path,path]),0)
        runner.assert_not_called()
        coverage=result["observation_coverage"]
        self.assertEqual([r["path"] for r in result["targets"]],[path,path])
        self.assertEqual(coverage["selected_paths"],2)
        self.assertEqual(coverage["distinct_paths"],1)
        self.assertEqual(coverage["valid_paths"],1)
        self.assertEqual(coverage["invalid_paths"],0)
        self.assertEqual(coverage["status_counts"],{"UNVERIFIED":2})
        self.assertEqual(coverage["lsof_status_counts"],{"NOT_RUN":1})

    def test_field_scope_independence(self):
        path="/tmp/wp1c-scope"
        identity=[1,2,3,4]
        row={"path":path,"device":1,"inode":2,"bytes":3,"mtime_ns":4}
        def doc(uid,status,pids):
            lsof={"status":status,"pids":pids,"complete":False}
            mapping={"matches":[],"fd_matches":[],"errors":[]}
            evidence={"identity":identity,"mapping":mapping,"lsof":lsof,
                      "namespaces":{"errors":[]},"containers":{"status":"OBSERVED"},
                      "status":ns.observation_status(mapping,lsof)}
            return {"effective_uid":uid,"targets":[{"path":path,"evidence":evidence}]}
        ordinary=doc(1001,"TIMEOUT",[])
        privileged=doc(0,"NOT_RUN",[])
        with patch.object(field,"exact_identity",return_value=identity):
            result=field.target_result(row,ordinary,privileged)
            self.assertEqual([e["status"] for e in result["observations"]],["UNVERIFIED","UNVERIFIED"])
            self.assertEqual([e["effective_uid"] for e in result["observations"]],[1001,0])
            self.assertEqual([e["source"] for e in result["observations"]],["ordinary","privileged"])
            positive=doc(0,"TIMEOUT",[42])
            result=field.target_result(row,ordinary,positive)
            self.assertEqual([e["status"] for e in result["observations"]],["UNVERIFIED","IN_USE_OBSERVED"])
            self.assertEqual(result["writer_fence"],"UNVERIFIED")
            self.assertEqual(result["authorization"],"BLOCKED")
            self.assertEqual(ordinary["targets"][0]["evidence"]["lsof"]["pids"],[])

    def test_field_missing_or_drifted_scope(self):
        path="/tmp/wp1c-scope"
        identity=[1,2,3,4]
        row={"path":path,"device":1,"inode":2,"bytes":3,"mtime_ns":4}
        evidence={"identity":identity,"status":"TARGET_DRIFT",
                  "mapping":{"matches":[],"fd_matches":[],"errors":[]},
                  "lsof":{"status":"TIMEOUT","pids":[42]}}
        ordinary={"effective_uid":1001,"targets":[{"path":path,"evidence":evidence}]}
        privileged={"effective_uid":0,"targets":[]}
        with patch.object(field,"exact_identity",return_value=identity):
            result=field.target_result(row,ordinary,privileged)
        self.assertEqual([e["status"] for e in result["observations"]],["IDENTITY_UNVERIFIED","UNVERIFIED"])
        self.assertEqual(result["writer_fence"],"UNVERIFIED")
        self.assertEqual(result["authorization"],"BLOCKED")
