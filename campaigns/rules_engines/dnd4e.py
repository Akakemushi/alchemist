"""
D&D 4th Edition rules engine.

Direct, behavior-preserving port of the formulas that used to be hardcoded
in expedition_engine.py and views.py._alchemy_check. Existing 4e campaigns
must produce identical results after the rest of the refactor routes through
this module instead of inlining these functions.
"""

import random

from . import RulesEngine, REGISTRY


class DnD4eRulesEngine(RulesEngine):
    def skill_check(self, bonus):
        return random.randint(1, 20) + bonus

    def refine_check(self, ability_value, skill_value):
        roll = random.randint(1, 20)
        ability_mod = (ability_value - 10) // 2
        return roll, roll + ability_mod + skill_value

    def assist_bonus(self, assist_result):
        if assist_result < 10:
            return 0
        return 1 + (assist_result - 10) // 5

    def forage_lookup(self, primary_result):
        if primary_result <= -1:
            return -1, 10
        elif primary_result <= 19:
            return 0, 20
        elif primary_result <= 24:
            return 1, 30
        elif primary_result <= 29:
            return 2, 40
        elif primary_result <= 34:
            return 3, 45
        elif primary_result <= 39:
            return 4, 50
        elif primary_result <= 44:
            return 5, 60
        elif primary_result <= 49:
            return 6, 65
        else:
            return 7, 70

    def fake_dc_base(self, level):
        return 10 + (level // 2)


REGISTRY["dnd4e"] = DnD4eRulesEngine()
