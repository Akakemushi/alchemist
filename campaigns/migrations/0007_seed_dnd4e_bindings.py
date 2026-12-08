from django.db import migrations


DND4E_SLUG = "dnd4e"

# role -> StatDefinition slug (must match the slugs created in
# characters/migrations/0004_remove_character_alchemy_bonus_and_more.py)
SKILL_ROLE_TO_STAT_SLUG = {
    "primary_forage": "nature",
    "assist_forage": "alchemy",
    "perception": "perception",
    "refine_ability": "intelligence",
    "refine_skill": "alchemy",
}

# role -> TraitDefinition slug
TRAIT_ROLE_TO_TRAIT_SLUG = {
    "detect_vibration": "tremorsense",
    "darkvision": "darkvision",
    "low_light_vision": "lowlightvision",
}


def seed_bindings(apps, schema_editor):
    GameSystem = apps.get_model("campaigns", "GameSystem")
    SystemSkillBinding = apps.get_model("campaigns", "SystemSkillBinding")
    SystemTraitBinding = apps.get_model("campaigns", "SystemTraitBinding")
    StatDefinition = apps.get_model("characters", "StatDefinition")
    TraitDefinition = apps.get_model("characters", "TraitDefinition")

    dnd4e = GameSystem.objects.get(slug=DND4E_SLUG)

    for role, stat_slug in SKILL_ROLE_TO_STAT_SLUG.items():
        stat_def = StatDefinition.objects.get(system=dnd4e, slug=stat_slug)
        SystemSkillBinding.objects.get_or_create(
            system=dnd4e, role=role, defaults={"stat_definition": stat_def},
        )

    for role, trait_slug in TRAIT_ROLE_TO_TRAIT_SLUG.items():
        trait_def = TraitDefinition.objects.get(system=dnd4e, slug=trait_slug)
        SystemTraitBinding.objects.get_or_create(
            system=dnd4e, role=role, defaults={"trait_definition": trait_def},
        )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0006_backfill_campaign_system'),
        ('campaigns', '0005_systemskillbinding_stat_definition_and_more'),
        ('characters', '0004_remove_character_alchemy_bonus_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_bindings, noop_reverse),
    ]
