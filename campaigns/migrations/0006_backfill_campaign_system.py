from django.db import migrations


DND4E_SLUG = "dnd4e"


def backfill_campaign_system(apps, schema_editor):
    GameSystem = apps.get_model("campaigns", "GameSystem")
    Campaign = apps.get_model("campaigns", "Campaign")
    dnd4e = GameSystem.objects.get(slug=DND4E_SLUG)
    Campaign.objects.filter(system__isnull=True).update(system=dnd4e)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('campaigns', '0004_seed_dnd4e_gamesystem'),
    ]

    operations = [
        migrations.RunPython(backfill_campaign_system, noop_reverse),
    ]
