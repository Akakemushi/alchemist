from django.db import migrations


def backfill_character_system(apps, schema_editor):
    Character = apps.get_model("characters", "Character")
    Campaign = apps.get_model("campaigns", "Campaign")
    CharacterStat = apps.get_model("characters", "CharacterStat")

    for char in Character.objects.all().only("id", "campaign_id", "home_campaign_id").iterator():
        system_id = None
        if char.campaign_id is not None:
            system_id = Campaign.objects.filter(pk=char.campaign_id).values_list("system_id", flat=True).first()
        elif char.home_campaign_id is not None:
            system_id = Campaign.objects.filter(pk=char.home_campaign_id).values_list("system_id", flat=True).first()
        else:
            system_id = CharacterStat.objects.filter(character_id=char.id).values_list(
                "stat_definition__system_id", flat=True
            ).first()

        if system_id is not None:
            Character.objects.filter(pk=char.pk).update(system_id=system_id)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("characters", "0005_character_system"),
    ]

    operations = [
        migrations.RunPython(backfill_character_system, noop_reverse),
    ]
