from django.contrib import admin
from .models import Character, EquippedItem, CharacterStat, CharacterTrait

admin.site.register(EquippedItem)


class CharacterStatInline(admin.TabularInline):
    model = CharacterStat
    extra = 0


class CharacterTraitInline(admin.TabularInline):
    model = CharacterTrait
    extra = 0


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ["name", "campaign", "system", "owner", "level"]
    list_filter = ["system"]
    inlines = [CharacterStatInline, CharacterTraitInline]
