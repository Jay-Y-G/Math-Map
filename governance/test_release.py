import unittest
from unittest.mock import patch
import release_check as c


class Gates(unittest.TestCase):
    def setUp(self):
        self.target = {"M1C_APPROVED_REQUEST_TAG":"exact", "M1C_ENABLE_RELEASE":"false"}
        self.s = dict(exists=True, repo=self.target.copy(), env={}, writer=1, write=True,
                      selected=True, bypass_block=True, self_block=True,
                      reviewers=[2], policies=[("tag","exact")])

    def test_config_only(self):
        self.assertFalse(c.evaluate(self.s, self.target, "dual"))

    def test_reject(self):
        for k, v in [("reviewers",[1]), ("reviewers",[1,2]), ("reviewers",[]),
                     ("write",False), ("self_block",False), ("bypass_block",None),
                     ("selected",False), ("policies",[("branch","exact")]),
                     ("policies",[("tag","*")]), ("policies",[("tag","exact"),("tag","other")]),
                     ("env",{"M1C_ENABLE_RELEASE":"true"}), ("env",self.target), ("repo",{}),
                     ("repo",{**self.target,"M1C_ENABLE_RELEASE":"true"})]:
            with self.subTest(k=k,v=v):
                self.assertTrue(c.evaluate({**self.s,k:v}, self.target, "dual"))

    def test_single_never_passes(self):
        state = dict(self.s, reviewers=[1], self_block=False)
        self.assertIn("proposal_only", c.evaluate(state, self.target, "single")[0])

    @patch("release_check.subprocess.run")
    def test_get_only(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = b'{}'
        c.get("actions/variables")
        self.assertEqual(run.call_args.args[0], ["gh","api","--hostname","github.com",
                         "--method","GET","repos/Jay-Y-G/Math-Map/actions/variables"])

    @patch("release_check.get")
    def test_mock_api(self, get):
        user = dict(id=2,login="reviewer")
        get.side_effect = [
            dict(name="m1c-release", can_admins_bypass=False,
                 deployment_branch_policy=dict(protected_branches=False,custom_branch_policies=True),
                 protection_rules=[dict(type="required_reviewers", prevent_self_review=True,
                                        reviewers=[dict(type="User",reviewer=user)])]),
            dict(total_count=1,branch_policies=[dict(type="tag",name="exact")]),
            dict(user=user,permission="read"), dict(user=dict(id=1),permission="admin"),
            dict(total_count=2,variables=[dict(name=k,value=v) for k,v in self.target.items()]),
            dict(total_count=0,variables=[])]
        self.assertEqual(c.live("writer"),self.s)

    @patch("release_check.get", return_value=dict(total_count=2, variables=[]))
    def test_incomplete(self, get):
        with self.assertRaises(ValueError):
            c.variables("actions/variables")
