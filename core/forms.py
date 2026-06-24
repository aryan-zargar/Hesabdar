from django import forms
from .models import Asset, AssetValueHistory, Transaction, Category, AssetType


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = ['name', 'asset_type', 'symbol', 'quantity', 'unit_value_toman', 'is_linked_to_transactions', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Gold Bar, USD Savings'}),
            'asset_type': forms.Select(attrs={'class': 'form-input'}),
            'symbol': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. USD, BTC, XAU'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.0001', 'placeholder': 'Amount / Units'}),
            'unit_value_toman': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'placeholder': 'Value per unit in Toman'}),
            'is_linked_to_transactions': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'notes': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Optional notes'}),
        }
        help_texts = {
            'is_linked_to_transactions': 'Automatically update balance when transactions are added/removed.',
        }


class UpdateAssetValueForm(forms.ModelForm):
    note = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Reason for update (optional)'}),
    )

    class Meta:
        model = Asset
        fields = ['unit_value_toman']
        widgets = {
            'unit_value_toman': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
        }
        labels = {
            'unit_value_toman': 'New Unit Value (Toman)',
        }


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['transaction_type', 'amount_toman', 'category', 'linked_asset', 'description', 'date']
        widgets = {
            'transaction_type': forms.Select(attrs={'class': 'form-input'}),
            'amount_toman': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'placeholder': 'Amount in Toman'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'linked_asset': forms.Select(attrs={'class': 'form-input'}),
            'description': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Description'}),
            'date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
        }
        labels = {
            'linked_asset': 'Link to Bank Account (optional)',
        }
        help_texts = {
            'linked_asset': 'Select a bank account to auto-update its balance.',
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(user=user)
        self.fields['category'].required = False
        # Only show linked bank accounts
        self.fields['linked_asset'].queryset = Asset.objects.filter(
            user=user, 
            asset_type=AssetType.BANK_ACCOUNT
        )
        self.fields['linked_asset'].required = False


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'transaction_type', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Category name'}),
            'transaction_type': forms.Select(attrs={'class': 'form-input'}),
            'color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
        }