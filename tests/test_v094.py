import unittest
from unittest.mock import patch
from core import workbench,planner

class WorkbenchTests(unittest.TestCase):
    def test_status(self):
        inv={"status":"OBSERVED","resources":[
            {"kind":"image","target":"a","class":"REVIEW_REQUIRED"},
            {"kind":"image","target":"b","class":"REVIEW_REQUIRED"},
            {"kind":"image","target":"c","class":"PROTECTED"},
            {"kind":"container","target":"d","image":"b","class":"REVIEW_REQUIRED"}]}
        self.assertEqual([x["cleanup_status"] for x in workbench.classify_docker(inv)],
                         ["BACKUP_REQUIRED","IN_USE","PROTECTED","BLOCKED"])
    def test_partial(self):
        inv={"status":"UNVERIFIED","resources":[{"kind":"image","target":"a","class":"REVIEW_REQUIRED"}]}
        self.assertEqual(workbench.classify_docker(inv)[0]["cleanup_status"],"UNVERIFIED")
    @patch("core.workbench.planner.validate")
    def test_full_not_ready(self,validate):
        self.assertEqual(workbench.plan_review({"mode":"full","docker":{"items":[]}},{} )["status"],"BLOCKED")
    @patch("core.workbench.planner.validate")
    def test_backup_required(self,validate):
        self.assertEqual(workbench.plan_review({"mode":"custom","docker":{"items":[{"kind":"image"}]}},{} )["status"],"BACKUP_REQUIRED")
    @patch("core.workbench.m.run")
    def test_option_injection(self,run):
        with self.assertRaises(ValueError): workbench.module("backup.data_backup","restore-host","a","--apply")
        run.assert_not_called()
    @patch("builtins.input",return_value="0")
    @patch("core.workbench.dispatch")
    def test_exit(self,dispatch,input):
        workbench.menu({}); dispatch.assert_not_called()
    @patch("core.workbench.report")
    @patch("core.workbench.review",return_value={})
    @patch("core.workbench.m.run")
    def test_full_review_only(self,run,review,report):
        workbench.dispatch("18",{}); run.assert_not_called()
        self.assertEqual(report.call_args.args[1]["authorization"],"BLOCKED")
    @patch("core.planner.collect_docker")
    def test_empty_plan_rejected(self,collect):
        with self.assertRaises(ValueError):
            planner.validate({"schema":1,"policy":{},"mode":"custom","docker":{"items":[],"daemon":"d"}},{})
        collect.assert_not_called()

if __name__=="__main__": unittest.main()
