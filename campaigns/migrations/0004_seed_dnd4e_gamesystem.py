from django.db import migrations


DND4E_SLUG = "dnd4e"
DND4E_NAME = "D&D 4e"


def seed_dnd4e(apps, schema_editor):
    GameSystem = apps.get_model("campaigns", "GameSystem")
    GameSystem.objects.get_or_create(
        slug=DND4E_SLUG, defaults={"name": DND4E_NAME, "basic_refine_dc": 14},
    )


def unseed_dnd4e(apps, schema_editor):
    GameSystem = apps.get_model("campaigns", "GameSystem")
    GameSystem.objects.filter(slug=DND4E_SLUG).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0004_gamesystem_systemskillbinding_systemtraitbinding_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_dnd4e, unseed_dnd4e),
    ]
