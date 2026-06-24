from django.contrib import admin
from .models import Asset, AssetValueHistory, Transaction, Category

@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ['name', 'asset_type', 'quantity', 'unit_value_toman', 'total_value_display', 'is_linked_to_transactions', 'updated_at']
    list_filter = ['asset_type', 'is_linked_to_transactions']
    search_fields = ['name', 'symbol']

    def total_value_display(self, obj):
        return f"{obj.total_value_toman:,.0f} T"
    total_value_display.short_description = 'Total Value'

@admin.register(AssetValueHistory)
class AssetValueHistoryAdmin(admin.ModelAdmin):
    list_display = ['asset', 'unit_value_toman', 'recorded_at']
    list_filter = ['asset', 'recorded_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['user', 'transaction_type', 'amount_toman', 'category', 'linked_asset', 'date']
    list_filter = ['transaction_type', 'category', 'date']
    search_fields = ['description']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'transaction_type', 'color', 'user']
    list_filter = ['transaction_type']