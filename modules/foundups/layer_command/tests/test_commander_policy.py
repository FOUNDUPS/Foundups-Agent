"""Offline commander grammar tests; no runtime/provider/model entry."""
import copy
import math
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import commander_policy as c


class CommanderPolicyTests(unittest.TestCase):
    def policy(self,scout="baseline",roles=None):
        return dict(version=c.VERSION,base_policy=copy.deepcopy(c.lab.INITIAL),
                    role_order=list(roles or c.ROLES),scout_action=scout)

    def view(self,**config):
        return c.arena.observe(c.arena.reset(92001,config),"A")

    def test_strict_grammar_validated_before_baseline_entry(self):
        invalid=[]
        for mutate in (lambda p:p.update(extra=True),lambda p:p.update(version=True),
                       lambda p:p.update(scout_action=True),lambda p:p.update(scout_action="attack"),
                       lambda p:p.update(role_order=["armor"]*4),lambda p:p.update(role_order=list(c.ROLES)[:3]),
                       lambda p:p["base_policy"]["parameters"].update(scout_bias=float("nan")),
                       lambda p:p["base_policy"]["parameters"].update(scout_bias=True)):
            p=self.policy();mutate(p);invalid.append(p)
        for policy in invalid:
            with self.subTest(policy=policy),patch.object(c.arena,"baseline_policy") as baseline:
                with self.assertRaises(ValueError): c.orders(self.view(),policy)
                baseline.assert_not_called()

    def test_internal_enumeration_cap_never_leaks_or_mutates_original(self):
        view=self.view(command_points=2)
        before=copy.deepcopy(view)
        base=c.arena.baseline_policy
        def spy(private,**kwargs):
            self.assertEqual(private["command_points"],8)
            self.assertIsNot(private,view)
            return base(private,**kwargs)
        with patch.object(c.arena,"baseline_policy",side_effect=spy):
            result=c.orders(view,self.policy())
        self.assertEqual(view,before)
        self.assertEqual(len(result["orders"]),2)
        for field in ("version","team","turn","observation_version"):
            self.assertEqual(result[field],view[field])
        self.assertEqual(set(result),{"version","team","turn","observation_version","orders"})

    def test_role_and_scout_modes_change_actual_orders(self):
        view=self.view(command_points=1)
        armor=c.orders(view,self.policy())
        scout=c.orders(view,self.policy("observe",["scout","armor","rover","support"]))
        move=c.orders(view,self.policy("move",["scout","armor","rover","support"]))
        self.assertEqual(armor["orders"][0]["unit_id"],"A0")
        self.assertEqual(scout["orders"],[dict(unit_id="A2",action="OBSERVE")])
        self.assertEqual(move["orders"][0]["action"],"MOVE")
        unit=next(u for u in view["own_units"] if u["id"]=="A2")
        wish=move["orders"][0]
        self.assertLessEqual(math.hypot(wish["x"]-unit["x"],wish["y"]-unit["y"]),view["unit_stats"]["scout"]["speed"]+1e-12)
        self.assertTrue(0<=wish["x"]<=1 and 0<=wish["y"]<=1)

    def test_observe_appends_skipped_scout_and_move_skips_zero_distance(self):
        view=self.view(command_points=8)
        view["turn"]=1
        scout=next(u for u in view["own_units"] if u["kind"]=="scout")
        scout.update(x=view["objective"]["x"],y=view["objective"]["y"])
        baseline=c.orders(view,self.policy())
        self.assertFalse(any(o["unit_id"]==scout["id"] for o in baseline["orders"]))
        observe=c.orders(view,self.policy("observe"))
        self.assertIn(dict(unit_id=scout["id"],action="OBSERVE"),observe["orders"])
        move=c.orders(view,self.policy("move"))
        self.assertFalse(any(o["unit_id"]==scout["id"] for o in move["orders"]))

    def test_multiple_supports_cannot_overspend_original_material(self):
        view=self.view(recruitment_budget=30,rosters={"A":["rover","support","support"],"B":["scout"]},command_points=8)
        view["material"]=1
        for unit in view["own_units"]: unit.update(x=.5,y=.5)
        view["own_units"][0]["hp"]=1
        result=c.orders(view,self.policy(roles=["support","rover","armor","scout"]))
        self.assertEqual(sum(o["action"]=="REPAIR" for o in result["orders"]),1)
        view["material"]=0
        result=c.orders(view,self.policy())
        self.assertFalse(any(o["action"]=="REPAIR" for o in result["orders"]))

    def test_empty_terminal_and_unseen_state_independence(self):
        a=self.view(horizon=1)
        b=c.arena.observe(c.arena.reset("different-hidden-seed",{"horizon":1,"rosters":{"A":list(c.ROLES),"B":["scout"]}}),"A")
        # Both own views have the same visible game data and binding. The policy
        # consumes no referee state, seed, invisible roster or private resources.
        self.assertEqual(a,b)
        self.assertEqual(c.orders(a,self.policy("move")),c.orders(b,self.policy("move")))
        a["own_units"]=[]
        self.assertEqual(c.orders(a,self.policy())["orders"],[])
        a["ended"]=True
        with self.assertRaises(ValueError): c.orders(a,self.policy())

    def test_real_referee_accepts_bounded_orders_over_full_short_match(self):
        state=c.arena.reset(92002,{"horizon":8})
        policy=self.policy("move",["scout","support","rover","armor"])
        while not state["ended"]:
            view=c.arena.observe(state,"A")
            orders=c.orders(view,policy)
            self.assertLessEqual(len(orders["orders"]),view["command_points"])
            state=c.arena.step(state,{"A":orders,"B":c.arena.baseline_policy(c.arena.observe(state,"B"))})
        self.assertTrue(state["ended"])
        self.assertEqual(state["turn"],8)


if __name__=="__main__":
    unittest.main()
