import unittest
from unittest.mock import patch
from core import planner,session,engine
from core.policy import protect,load_config

class WizardTests(unittest.TestCase):
    def inv(self):
        return {"status":"OBSERVED","resources":[
            {"kind":"container","target":"c","class":"REVIEW_REQUIRED","running":False,"image":"i","mounts":[{"Type":"volume","Name":"v"}]},
            {"kind":"image","target":"i","class":"REVIEW_REQUIRED"},
            {"kind":"volume","target":"v","class":"REVIEW_REQUIRED"},
            {"kind":"network","target":"n","class":"PROTECTED"}]}
    def test_protection(self):
        self.assertEqual(protect("image","x",{"RepoTags":["nvcr.io/nvidia/test:latest"]},load_config()),"PROTECTED")
    def test_dependency(self):
        for target in [("image","i"),("volume","v"),("network","n")]:
            with self.assertRaises(ValueError): planner.check_selection(self.inv(),[target],"full")
    def test_selected_dependency(self):
        self.assertTrue(planner.check_selection(self.inv(),[("container","c"),("image","i"),("volume","v")],"full"))
    def test_keep(self):
        with self.assertRaises(ValueError): planner.check_selection(self.inv(),[("container","c")],"keep-models")
    def test_partial(self):
        i=self.inv(); i["status"]="UNVERIFIED"
        with self.assertRaises(ValueError): planner.check_selection(i,[("container","c")],"custom")
    def test_pending_intent(self):
        rows=[{"event":"start","plan":"p"},{"event":"intent","index":0}]
        with self.assertRaises(ValueError): session.progress(rows,"p",1)
        self.assertEqual(session.progress(rows+[{"event":"done","index":0}],"p",1),1)
    def test_plan_mismatch(self):
        with self.assertRaises(ValueError): session.progress([{"event":"start","plan":"other"}],"p",1)
    @patch("core.engine.planner.validate")
    @patch("core.engine.m.run")
    def test_dry(self,run,validate):
        engine.run_plan({"docker":{"items":[]},"scope":"test"},{},"unused")
        run.assert_not_called()
    @patch("core.engine.m.run")
    def test_backup_required(self,run):
        with self.assertRaises(ValueError): engine.run_plan({"docker":{"items":[]},"scope":"test"},{},"unused",apply=True)
        run.assert_not_called()

if __name__=="__main__": unittest.main()
