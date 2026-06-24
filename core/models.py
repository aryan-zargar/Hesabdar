from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal


class AssetType(models.TextChoices):
    GOLD = 'GOLD', 'Gold'
    FOREIGN_CURRENCY = 'FOREX', 'Foreign Currency'
    STOCK_CRYPTO = 'STOCK', 'Stock / Crypto'
    BANK_ACCOUNT = 'BANK', 'Bank Account'
    OTHER = 'OTHER', 'Other'


class Asset(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assets')
    name = models.CharField(max_length=120)
    asset_type = models.CharField(max_length=10, choices=AssetType.choices, default=AssetType.OTHER)
    # How much of this asset the user holds (e.g. grams of gold, units of USD)
    quantity = models.DecimalField(max_digits=20, decimal_places=4)
    # Current unit value in Toman
    unit_value_toman = models.DecimalField(max_digits=20, decimal_places=2)
    # Optional symbol/ticker e.g. USD, BTC, AAPL
    symbol = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)
    # Link bank accounts to transactions
    is_linked_to_transactions = models.BooleanField(default=False, help_text="Auto-update balance from transactions")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.name} ({self.get_asset_type_display()})"

    @property
    def total_value_toman(self):
        return self.quantity * self.unit_value_toman


class AssetValueHistory(models.Model):
    """Logs every change to asset unit value over time."""
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='value_history')
    unit_value_toman = models.DecimalField(max_digits=20, decimal_places=2)
    recorded_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self):
        return f"{self.asset.name} @ {self.unit_value_toman} on {self.recorded_at.date()}"


class TransactionType(models.TextChoices):
    INCOME = 'IN', 'Income'
    EXPENSE = 'OUT', 'Expense'


class Category(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=80)
    transaction_type = models.CharField(max_length=3, choices=TransactionType.choices)
    color = models.CharField(max_length=7, default='#6366f1')  # hex color

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Transaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=3, choices=TransactionType.choices)
    amount_toman = models.DecimalField(max_digits=20, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)
    date = models.DateField(default=timezone.now)
    linked_asset = models.ForeignKey(
        Asset, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='linked_transactions',
        limit_choices_to={'asset_type': AssetType.BANK_ACCOUNT}
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_transaction_type_display()} {self.amount_toman} T on {self.date}"

    def update_linked_asset(self):
        """Update the linked bank account balance based on this transaction."""
        if not self.linked_asset:
            return
        
        if self.transaction_type == 'IN':
            self.linked_asset.quantity += self.amount_toman
        elif self.transaction_type == 'OUT':
            self.linked_asset.quantity -= self.amount_toman
        
        self.linked_asset.save()

    def reverse_linked_asset(self):
        """Reverse the effect on linked bank account (for edits/deletes)."""
        if not self.linked_asset:
            return
        
        if self.transaction_type == 'IN':
            self.linked_asset.quantity -= self.amount_toman
        elif self.transaction_type == 'OUT':
            self.linked_asset.quantity += self.amount_toman
        
        self.linked_asset.save()