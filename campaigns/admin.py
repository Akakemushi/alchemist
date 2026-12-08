from django.contrib import admin

from characters.models import StatDefinition, TraitDefinition

from .models import Campaign, CampaignMembership, Expedition, GameSystem, SystemSkillBinding, SystemTraitBinding

admin.site.register(Campaign)
admin.site.register(CampaignMembership)
admin.site.register(Expedition)


class StatDefinitionInline(admin.TabularInline):
    model = StatDefinition
    extra = 1


class TraitDefinitionInline(admin.TabularInline):
    model = TraitDefinition
    extra = 1


class SystemSkillBindingInline(admin.TabularInline):
    model = SystemSkillBinding
    extra = 0


class SystemTraitBindingInline(admin.TabularInline):
    model = SystemTraitBinding
    extra = 0


@admin.register(GameSystem)
class GameSystemAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "basic_refine_dc"]
    inlines = [StatDefinitionInline, TraitDefinitionInline, SystemSkillBindingInline, SystemTraitBindingInline]
