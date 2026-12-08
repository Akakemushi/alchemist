from django.contrib import admin
from .models import Item, ItemModifier

admin.site.register(ItemModifier)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["name", "system", "item_type"]
    list_filter = ["system", "item_type"]
