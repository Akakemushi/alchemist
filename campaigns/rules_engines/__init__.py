"""
Per-system resolution logic.

Reagent/character/item DATA varies by system through `system` FKs scattered
across the data models. The actual FORMULAS — how a check result becomes an
outcome — can't be data, since they're genuine logic (a lookup table, an
ability-modifier convention, a level-scaling rule). Each system gets one
small module here implementing RulesEngine; `expedition_engine.py` and the
refining logic in `views.py` call through REGISTRY instead of hardcoding any
one system's math.

Assumes a d20-family system throughout (ability scores, a d20 roll, a DC to
beat) — deliberately not generic enough to cover a dice-pool or percentile
system. A future system that doesn't fit this shape needs its own larger
design, not just a new module here.
"""

import random


class RulesEngine:
    """Interface every system module implements. See module docstring."""

    def skill_check(self, bonus):
        """d20 + a flat bonus. Covers PRIMARY_FORAGE/ASSIST_FORAGE/PERCEPTION —
        each is a flat-bonus check with no separate ability-mod step, since
        that's already baked into the bonus by whatever this system calls
        'trained.' Returns the total."""
        raise NotImplementedError

    def refine_check(self, ability_value, skill_value):
        """Refining's check shape differs from skill_check: it adds a
        separately-computed ability modifier on top of a skill bonus.
        Returns (raw_roll, total)."""
        raise NotImplementedError

    def assist_bonus(self, assist_result):
        """Bonus the foraging assist check (ASSIST_FORAGE) grants to the
        primary foraging check (PRIMARY_FORAGE), given the assist check's
        result."""
        raise NotImplementedError

    def forage_lookup(self, primary_result):
        """Given the primary foraging check's result, return
        (bonus_potentials, real_chance_pct)."""
        raise NotImplementedError

    def fake_dc_base(self, level):
        """Level-scaling component of a dud item's search DC. The caller
        adds its own dice-roll noise on top; this is just the part that
        varies by system (e.g. half-level vs. proficiency-bonus scaling)."""
        raise NotImplementedError


REGISTRY = {}


def get_engine(system):
    """Look up the active RulesEngine for a GameSystem (or its slug)."""
    slug = system.slug if hasattr(system, "slug") else system
    try:
        return REGISTRY[slug]
    except KeyError:
        raise LookupError(f"No rules engine registered for system '{slug}'.")


def get_character_skill_value(character, system, role):
    """Resolve a SkillRole to this character's CharacterStat value for
    whatever StatDefinition the system binds that role to. Defaults to 0 if
    the character has no row for that stat yet."""
    from ..models import SystemSkillBinding

    binding = SystemSkillBinding.objects.filter(system=system, role=role).select_related("stat_definition").first()
    if binding is None:
        return 0
    stat = character.stats.filter(stat_definition=binding.stat_definition).first()
    return stat.value if stat else 0


def character_has_trait(character, system, role):
    """Resolve a TraitRole to whether this character has the TraitDefinition
    the system binds that role to. False if the system has no binding for
    that role, or the character lacks the trait."""
    from ..models import SystemTraitBinding

    binding = SystemTraitBinding.objects.filter(system=system, role=role).select_related("trait_definition").first()
    if binding is None:
        return False
    return character.traits.filter(trait_definition=binding.trait_definition).exists()


# Importing here (rather than at module top) registers each system's engine
# into REGISTRY without creating an import cycle, since these modules import
# RulesEngine from this module.
from . import dnd4e  # noqa: E402,F401
from . import dnd5e  # noqa: E402,F401
