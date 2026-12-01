import unittest
from unittest.mock import patch
import reset_plan as p
import quarantine_recovery as q

class Plans(unittest.TestCase):
    @patch("reset_plan.inspect")
    def test_keep_models(self,i):
        with self.assertRaises(ValueError): p.make_plan([("volume","data")],True)
        i.assert_not_called()
    @patch("reset_plan.inspect")
    def test_duplicate(self,i):
        with self.assertRaises(ValueError): p.make_plan([("volume","data")]*2)
        i.assert_not_called()
    @patch("reset_plan.validate")
    @patch("reset_plan.m.run")
    def test_dry(self,run,validate):
        p.execute({"items":[]})
        run.assert_not_called()
    @patch("reset_plan.make_plan",return_value={})
    def test_drift(self,make):
        with self.assertRaises(ValueError): p.validate({"schema":1,"daemon":"x","keep_models":False,"items":[]})
    def test_compare(self):
        a={"docker":{k:["a"] for k in p.KINDS},"disk_free_bytes":1,"meminfo":{}}
        b={"docker":{k:[] for k in p.KINDS},"disk_free_bytes":10,"meminfo":{}}
        b["docker"]["volume"]={"unverified":"error"}
        c=p.compare(a,b)
        self.assertEqual(c["disk_free_delta_bytes"],9)
        self.assertEqual(c["docker"]["container"]["removed"],["a"])
        self.assertEqual(c["docker"]["volume"],"UNVERIFIED")
    def test_protected(self):
        with self.assertRaises(ValueError): q.candidate("/etc/passwd")

if __name__=="__main__": unittest.main()
