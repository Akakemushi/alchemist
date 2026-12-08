"""
D&D 5th Edition rules engine — PLACEHOLDER.

Registered purely so a 5e campaign has *some* engine to resolve against and
doesn't raise LookupError; every formula below is a straight copy of 4e's
math, not a real 5e design decision (no 5e ability-mod/proficiency
convention or forage/DC balancing has been authored). Replace the bodies of
these methods once you've decided how 5e should actually resolve checks —
nothing else in the codebase needs to change to do so.
"""

import random

from . import RulesEngine, REGISTRY


class DnD5eRulesEngine(RulesEngine):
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


REGISTRY["dnd5e"] = DnD5eRulesEngine()
