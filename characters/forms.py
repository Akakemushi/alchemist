from django import forms
from django.contrib.auth import get_user_model

from campaigns.models import Campaign, CampaignMembership

from .models import Character, StatDefinition, CharacterStat, TraitDefinition, CharacterTrait

User = get_user_model()

STAT_FIELD_PREFIX = 'stat_'
TRAIT_FIELD_PREFIX = 'trait_'


def _add_class(fields):
    for field in fields.values():
        field.widget.attrs.setdefault('class', 'form-control')


def _campaign_qs(user):
    ids = CampaignMembership.objects.filter(user=user).values_list('campaign_id', flat=True)
    return Campaign.objects.filter(id__in=ids).select_related('created_by').order_by('name')


def _campaign_label(obj):
    creator = obj.created_by.username if obj.created_by else '?'
    return f"{obj.name} ({creator})"


class _CharacterBaseForm(forms.ModelForm):
    class Meta:
        model = Character
        fields = ['name', 'level', 'image']
        widgets = {
            'level': forms.NumberInput(attrs={'min': 1, 'max': 50}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        _add_class(self.fields)


class CharacterEditForm(_CharacterBaseForm):
    """
    Stats/traits aren't model fields anymore (StatDefinition/TraitDefinition
    are system-defined data), so this form adds one extra field per
    definition belonging to the character's campaign's system, and persists
    them to CharacterStat/CharacterTrait itself rather than through the
    model's own save(). A character with no campaign has no known system,
    so no stat/trait fields are added at all.
    """

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        self.stat_definitions = []
        self.trait_definitions = []

        system = None
        if self.instance and self.instance.campaign_id:
            system = self.instance.campaign.system

        if system is not None:
            existing_stats = {}
            existing_trait_ids = set()
            if self.instance.pk:
                existing_stats = {s.stat_definition_id: s.value for s in self.instance.stats.all()}
                existing_trait_ids = set(self.instance.traits.values_list('trait_definition_id', flat=True))

            self.stat_definitions = list(StatDefinition.objects.filter(system=system))
            for stat_def in self.stat_definitions:
                field_name = f'{STAT_FIELD_PREFIX}{stat_def.pk}'
                self.fields[field_name] = forms.IntegerField(
                    label=stat_def.name,
                    min_value=stat_def.min_value,
                    max_value=stat_def.max_value,
                    initial=existing_stats.get(stat_def.pk, 0),
                    widget=forms.NumberInput(attrs={
                        'min': stat_def.min_value, 'max': stat_def.max_value, 'class': 'form-control',
                    }),
                )

            self.trait_definitions = list(TraitDefinition.objects.filter(system=system))
            for trait_def in self.trait_definitions:
                field_name = f'{TRAIT_FIELD_PREFIX}{trait_def.pk}'
                self.fields[field_name] = forms.BooleanField(
                    label=trait_def.name,
                    required=False,
                    initial=trait_def.pk in existing_trait_ids,
                    widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
                )

    def stat_field_groups(self):
        """
        For template rendering: [(category, [bound fields]), ...], grouped in
        first-seen order. A category with no fields for this system simply
        never appears, so the template never renders an empty section.
        """
        groups = {}
        order = []
        for stat_def in self.stat_definitions:
            category = stat_def.category or ''
            if category not in groups:
                groups[category] = []
                order.append(category)
            groups[category].append(self[f'{STAT_FIELD_PREFIX}{stat_def.pk}'])
        return [(category, groups[category]) for category in order]

    def trait_bound_fields(self):
        return [self[f'{TRAIT_FIELD_PREFIX}{trait_def.pk}'] for trait_def in self.trait_definitions]

    def save(self, commit=True):
        character = super().save(commit=commit)
        if commit:
            self.save_stats_and_traits(character)
        return character

    def save_stats_and_traits(self, character):
        """
        Call this explicitly after save(commit=False) + character.save() —
        character_edit's view does its own slug recompute between the two,
        so it can't rely on save(commit=True) doing this automatically.
        """
        for stat_def in self.stat_definitions:
            value = self.cleaned_data.get(f'{STAT_FIELD_PREFIX}{stat_def.pk}', 0)
            CharacterStat.objects.update_or_create(
                character=character, stat_definition=stat_def, defaults={'value': value},
            )
        selected_trait_ids = {
            trait_def.pk for trait_def in self.trait_definitions
            if self.cleaned_data.get(f'{TRAIT_FIELD_PREFIX}{trait_def.pk}')
        }
        CharacterTrait.objects.filter(
            character=character, trait_definition__in=self.trait_definitions,
        ).exclude(trait_definition_id__in=selected_trait_ids).delete()
        for trait_def in self.trait_definitions:
            if trait_def.pk in selected_trait_ids:
                CharacterTrait.objects.get_or_create(character=character, trait_definition=trait_def)


class CharacterCreateForm(_CharacterBaseForm):
    """
    No dynamic stat/trait fields here — at creation time the campaign (and
    therefore the system) is just another form choice, not yet fixed, so
    there's nothing to source field definitions from. Stats/traits get filled
    in afterward via CharacterEditForm, once the character actually belongs
    to a campaign.
    """
    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.none(),
        required=False,
        empty_label='No Campaign',
        label='Campaign',
    )
    field_order = ['name', 'campaign', 'level', 'image']

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        if user:
            self.fields['campaign'].queryset = _campaign_qs(user)
        self.fields['campaign'].label_from_instance = _campaign_label
        self.fields['campaign'].widget.attrs['class'] = 'form-control'


class CharacterCopyForm(forms.Form):
    """
    `character` is the character being copied — its stats/traits carry over
    verbatim to the copy, so the target campaign choices are narrowed to its
    committed system (if it has one yet) to keep the copy from landing
    somewhere its stats don't make sense.
    """
    name = forms.CharField(max_length=50, label='Name for Copy')
    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.none(),
        required=False,
        empty_label='No Campaign',
        label='Target Campaign',
    )

    def __init__(self, *args, user=None, character=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Campaign.objects.none()
        if user:
            qs = _campaign_qs(user)
            if character is not None and character.system_id is not None:
                qs = qs.filter(system_id=character.system_id)
        self.fields['campaign'].queryset = qs
        self.fields['campaign'].label_from_instance = _campaign_label
        _add_class(self.fields)


class CharacterMoveInForm(forms.Form):
    """
    Used when moving a no-campaign character into a campaign. `character`'s
    committed system (once set) narrows the choices to campaigns running
    that same system — see Character.system.
    """
    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.none(),
        required=True,
        label='Target Campaign',
    )

    def __init__(self, *args, user=None, character=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Campaign.objects.none()
        if user:
            qs = _campaign_qs(user)
            if character is not None and character.system_id is not None:
                qs = qs.filter(system_id=character.system_id)
        self.fields['campaign'].queryset = qs
        self.fields['campaign'].label_from_instance = _campaign_label
        _add_class(self.fields)


class CharacterTransferForm(forms.Form):
    username = forms.CharField(max_length=150, label='Transfer to Username')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_class(self.fields)

    def clean_username(self):
        username = self.cleaned_data['username']
        try:
            self._target_user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise forms.ValidationError(f'No user found with username "{username}".')
        return username

    def get_target_user(self):
        return getattr(self, '_target_user', None)
