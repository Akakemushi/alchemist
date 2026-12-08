from django.contrib import admin
from .models import Reagent, Biome, PotionEffect, PotionEffectLevel, ReagentStatBlock

admin.site.register(Biome)
admin.site.register(PotionEffectLevel)


class ReagentStatBlockInline(admin.TabularInline):
    model = ReagentStatBlock
    extra = 1


@admin.register(Reagent)
class ReagentAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "rarity"]
    inlines = [ReagentStatBlockInline]


@admin.register(PotionEffect)
class PotionEffectAdmin(admin.ModelAdmin):
    list_display = ["name", "system"]
    list_filter = ["system"]
