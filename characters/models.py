from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.text import slugify
from django.conf import settings

# class Party(models.Model):
#     name = models.CharField(max_length=100)
#     slug = models.SlugField(max_length=100, blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)

#     def __str__(self):
#         return self.name

#     def save(self, *args, **kwargs):
#         if not self.slug:
#             self.slug = slugify(self.name)
#         super().save(*args, **kwargs)

class Character(models.Model):
    name = models.CharField(max_length=50, db_index=True)
    slug = models.SlugField(max_length=50, blank=True)
    campaign = models.ForeignKey("campaigns.Campaign", null=True, blank=True, on_delete=models.SET_NULL, related_name="characters")
    home_campaign = models.ForeignKey("campaigns.Campaign", null=True, blank=True, on_delete=models.SET_NULL, related_name="home_characters")
    # Set once, the first time this character ever joins a campaign, and never
    # changed automatically afterward — unlike home_campaign, this survives
    # that campaign being deleted or the character being transferred to a new
    # owner, so it keeps working as a guardrail against moving a character
    # into a campaign running a different (and likely incompatible) system
    # even after home_campaign has gone back to None.
    system = models.ForeignKey("campaigns.GameSystem", null=True, blank=True, on_delete=models.PROTECT, related_name="committed_characters")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="characters")
    # party = models.ForeignKey(Party, on_delete=models.SET_NULL, null=True, blank=True, related_name="characters")
    level = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(50)], default=1)
    #items = models.ManyToManyField("item.Item", through="item.CharacterItem", related_name="characters", blank=True) this was commented out in favor of the new inventory system.
    image = models.ImageField(upload_to="characters/", blank=True, null=True)
    is_locked = models.BooleanField(default=False)
    lab_minutes = models.PositiveIntegerField(default=0)
    lab_time_unlimited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def can_join(self, campaign):
        """Return True if this character is allowed to enter the given campaign."""
        if self.home_campaign_id is not None:
            return self.home_campaign_id == campaign.pk
        if self.system_id is not None:
            return self.system_id == campaign.system_id
        return True

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "campaign"],
                condition=models.Q(campaign__isnull=False),
                name="unique_character_name_per_campaign",
            ),
            models.UniqueConstraint(
                fields=["campaign", "slug"],
                condition=models.Q(campaign__isnull=False),
                name="unique_slug_per_campaign",
            ),
            models.UniqueConstraint(
                fields=["owner", "slug"],
                condition=models.Q(campaign__isnull=True),
                name="unique_slug_no_campaign",
            ),
        ]

class StatDefinition(models.Model):
    """
    One named numeric stat (ability score or skill) that a GameSystem defines.
    Replaces the old fixed Character fields (strength, alchemy_bonus, etc.)
    so a new RPG system can bring its own stat list as pure data.
    """
    system = models.ForeignKey("campaigns.GameSystem", on_delete=models.CASCADE, related_name="stat_definitions")
    name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=50, blank=True)
    # Free text, used only to group stats visually (e.g. "Ability Score" vs
    # "Skill"). A system with no stats in some category simply has none, and
    # the UI omits that section rather than showing it empty.
    category = models.CharField(max_length=50, blank=True)
    min_value = models.IntegerField(default=0)
    max_value = models.IntegerField(default=50)
    sort_order = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f"{self.name} ({self.system})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["system", "sort_order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["system", "slug"], name="unique_stat_slug_per_system"),
        ]


class CharacterStat(models.Model):
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="stats")
    stat_definition = models.ForeignKey(StatDefinition, on_delete=models.PROTECT, related_name="character_values")
    value = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.character} — {self.stat_definition.name}: {self.value}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["character", "stat_definition"], name="unique_stat_per_character"),
        ]


class TraitDefinition(models.Model):
    """
    One named boolean trait (darkvision, etc.) that a GameSystem defines.
    """
    system = models.ForeignKey("campaigns.GameSystem", on_delete=models.CASCADE, related_name="trait_definitions")
    name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.name} ({self.system})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["system", "name"]
        constraints = [
            models.UniqueConstraint(fields=["system", "slug"], name="unique_trait_slug_per_system"),
        ]


class CharacterTrait(models.Model):
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="traits")
    trait_definition = models.ForeignKey(TraitDefinition, on_delete=models.PROTECT, related_name="character_grants")

    def __str__(self):
        return f"{self.character} has {self.trait_definition.name}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["character", "trait_definition"], name="unique_trait_per_character"),
        ]


# The below has been commented out in favor of the new inventory system.
# class CharacterItem(models.Model):
#     character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="inventory")
#     item = models.ForeignKey("item.Item", on_delete=models.PROTECT, related_name="owned_by")
#     quantity = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1)])
#     is_equipped = models.BooleanField(default=False)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         constraints = [
#             models.UniqueConstraint(fields=["character", "item"], name="uniq_character_item")
#         ]


class EquipSlot(models.TextChoices):
    HEAD   = ("head",   "Head")
    NECK   = ("neck",   "Neck")
    ARMOR  = ("armor",  "Armor")
    ARM    = ("arm",    "Arm")
    HAND   = ("hand",   "Hand")
    HAND_1 = ("hand_1", "Main Hand")   # weapon or implement
    HAND_2 = ("hand_2", "Off Hand")    # weapon or implement (one-handed only)
    WAIST  = ("waist",  "Waist")
    FEET   = ("feet",   "Feet")
    RING_1 = ("ring_1", "Ring (1)")
    RING_2 = ("ring_2", "Ring (2)")


# Maps each slot to the set of item_type values allowed in it.
_SLOT_ALLOWED_TYPES = {
    EquipSlot.HEAD:   {"head"},
    EquipSlot.NECK:   {"neck"},
    EquipSlot.ARMOR:  {"armor"},
    EquipSlot.ARM:    {"arm"},
    EquipSlot.HAND:   {"hand"},
    EquipSlot.HAND_1: {"weapon", "implement"},
    EquipSlot.HAND_2: {"weapon", "implement"},
    EquipSlot.WAIST:  {"waist"},
    EquipSlot.FEET:   {"feet"},
    EquipSlot.RING_1: {"ring"},
    EquipSlot.RING_2: {"ring"},
}

# HAND_1 and HAND_2 share the two physical hands.
_SLOT_PAIRS = {
    EquipSlot.HAND_1: EquipSlot.HAND_2,
    EquipSlot.HAND_2: EquipSlot.HAND_1,
}


class EquippedItem(models.Model):
    character      = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="equipped_items")
    inventory_item = models.OneToOneField("inventory.InventoryItem", on_delete=models.CASCADE, related_name="equipped_as")
    slot           = models.CharField(max_length=15, choices=EquipSlot.choices)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["character", "slot"], name="unique_item_per_slot"),
        ]

    def __str__(self):
        return f"{self.character} — {self.get_slot_display()}: {self.inventory_item.item}"

    def clean(self):
        super().clean()
        if self.inventory_item_id and self.character_id:
            # Verify the inventory item belongs to this character.
            entry_character = self.inventory_item.inventory_entry.character
            if entry_character is None or entry_character.pk != self.character_id:
                raise ValidationError("You can only equip items that are in your inventory.")
        if self.slot and self.inventory_item_id:
            item = self.inventory_item.item
            # Verify the item type is allowed in this slot.
            allowed = _SLOT_ALLOWED_TYPES.get(self.slot, set())
            if item.item_type not in allowed:
                allowed_display = " or ".join(sorted(allowed))
                raise ValidationError({
                    "inventory_item": (
                        f"The {self.get_slot_display()} slot accepts {allowed_display} items, "
                        f"but '{item}' is type '{item.item_type}'."
                    )
                })
            # Two-handed validation for hand slots.
            paired_slot = _SLOT_PAIRS.get(self.slot)
            if paired_slot and self.character_id:
                if item.is_two_handed and self.slot == EquipSlot.HAND_2:
                    raise ValidationError({
                        "inventory_item": "Two-handed items must be equipped in the main hand slot."
                    })
                paired_qs = EquippedItem.objects.filter(
                    character_id=self.character_id, slot=paired_slot,
                ).select_related("inventory_item__item")
                if self.pk:
                    paired_qs = paired_qs.exclude(pk=self.pk)
                paired = paired_qs.first()
                if paired:
                    paired_item = paired.inventory_item.item
                    if item.is_two_handed:
                        raise ValidationError({
                            "inventory_item": (
                                f"Cannot equip a two-handed item while '{paired_item}' "
                                f"occupies the off-hand slot. Unequip it first."
                            )
                        })
                    if paired_item.is_two_handed:
                        raise ValidationError({
                            "slot": (
                                f"Cannot use the off-hand slot while '{paired_item}' "
                                f"(two-handed) is equipped in the main hand slot."
                            )
                        })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)