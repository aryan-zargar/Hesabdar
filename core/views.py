from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib import messages
from django.db.models import Sum, Q
from django.db import transaction as db_transaction
from django.utils import timezone
from decimal import Decimal
import json

from .models import Asset, AssetValueHistory, Transaction, Category, TransactionType, AssetType
from .forms import AssetForm, UpdateAssetValueForm, TransactionForm, CategoryForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'auth/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Create default categories
            defaults = [
                ('Salary', 'IN', '#22c55e'), ('Freelance', 'IN', '#10b981'), ('Other Income', 'IN', '#6366f1'),
                ('Food', 'OUT', '#f97316'), ('Transport', 'OUT', '#ef4444'), ('Housing', 'OUT', '#8b5cf6'),
                ('Health', 'OUT', '#ec4899'), ('Entertainment', 'OUT', '#f59e0b'), ('Other', 'OUT', '#6b7280'),
            ]
            for name, ttype, color in defaults:
                Category.objects.create(user=user, name=name, transaction_type=ttype, color=color)
            
            # Create a default bank account
            Asset.objects.create(
                user=user,
                name='Main Bank Account',
                asset_type=AssetType.BANK_ACCOUNT,
                quantity=0,
                unit_value_toman=1,
                symbol='IRR',
                is_linked_to_transactions=True,
                notes='Default linked bank account',
            )
            
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'auth/register.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    assets = Asset.objects.filter(user=request.user)
    total_assets = sum(a.total_value_toman for a in assets)

    # This month income / expense
    now = timezone.now()
    month_qs = Transaction.objects.filter(user=request.user, date__year=now.year, date__month=now.month)
    month_income = month_qs.filter(transaction_type='IN').aggregate(s=Sum('amount_toman'))['s'] or Decimal('0')
    month_expense = month_qs.filter(transaction_type='OUT').aggregate(s=Sum('amount_toman'))['s'] or Decimal('0')

    recent_transactions = Transaction.objects.filter(user=request.user)[:7]

    # Asset breakdown by type for chart
    type_data = {}
    for a in assets:
        label = a.get_asset_type_display()
        type_data[label] = float(type_data.get(label, 0)) + float(a.total_value_toman)

    context = {
        'assets': assets,
        'total_assets': total_assets,
        'month_income': month_income,
        'month_expense': month_expense,
        'net': month_income - month_expense,
        'recent_transactions': recent_transactions,
        'asset_chart_labels': json.dumps(list(type_data.keys())),
        'asset_chart_values': json.dumps(list(type_data.values())),
    }
    return render(request, 'core/dashboard.html', context)


# ── Assets ──────────────────────────────────────────────────────────────────

@login_required
def asset_list(request):
    assets = Asset.objects.filter(user=request.user)
    total = sum(a.total_value_toman for a in assets)
    return render(request, 'core/asset_list.html', {'assets': assets, 'total': total})


@login_required
def asset_create(request):
    if request.method == 'POST':
        form = AssetForm(request.POST)
        if form.is_valid():
            asset = form.save(commit=False)
            asset.user = request.user
            asset.save()
            AssetValueHistory.objects.create(
                asset=asset,
                unit_value_toman=asset.unit_value_toman,
                note='Initial value',
            )
            messages.success(request, f'Asset "{asset.name}" added.')
            return redirect('asset_list')
    else:
        form = AssetForm()
    return render(request, 'core/asset_form.html', {'form': form, 'action': 'Add Asset'})


@login_required
def asset_detail(request, pk):
    asset = get_object_or_404(Asset, pk=pk, user=request.user)
    history = asset.value_history.all()[:30]
    
    # Get linked transactions if this is a bank account
    linked_transactions = asset.linked_transactions.all()[:10] if asset.asset_type == AssetType.BANK_ACCOUNT else []
    
    # Build chart data
    chart_dates = json.dumps([str(h.recorded_at.date()) for h in reversed(list(history))])
    chart_values = json.dumps([float(h.unit_value_toman) for h in reversed(list(history))])
    
    return render(request, 'core/asset_detail.html', {
        'asset': asset,
        'history': history,
        'linked_transactions': linked_transactions,
        'chart_dates': chart_dates,
        'chart_values': chart_values,
    })


@login_required
def asset_update_value(request, pk):
    asset = get_object_or_404(Asset, pk=pk, user=request.user)
    if request.method == 'POST':
        form = UpdateAssetValueForm(request.POST, instance=asset)
        if form.is_valid():
            note = form.cleaned_data.get('note', '')
            asset.unit_value_toman = form.cleaned_data['unit_value_toman']
            asset.save()
            AssetValueHistory.objects.create(
                asset=asset,
                unit_value_toman=asset.unit_value_toman,
                note=note,
            )
            messages.success(request, 'Asset value updated and logged.')
            return redirect('asset_detail', pk=pk)
    else:
        form = UpdateAssetValueForm(instance=asset)
    return render(request, 'core/asset_update_value.html', {'form': form, 'asset': asset})


@login_required
def asset_edit(request, pk):
    asset = get_object_or_404(Asset, pk=pk, user=request.user)
    if request.method == 'POST':
        form = AssetForm(request.POST, instance=asset)
        if form.is_valid():
            form.save()
            messages.success(request, 'Asset updated.')
            return redirect('asset_detail', pk=pk)
    else:
        form = AssetForm(instance=asset)
    return render(request, 'core/asset_form.html', {'form': form, 'action': 'Edit Asset', 'asset': asset})


@login_required
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk, user=request.user)
    if request.method == 'POST':
        asset.delete()
        messages.success(request, 'Asset deleted.')
        return redirect('asset_list')
    return render(request, 'core/confirm_delete.html', {'object': asset, 'type': 'Asset'})


# ── Transactions ─────────────────────────────────────────────────────────────

@login_required
def transaction_list(request):
    qs = Transaction.objects.filter(user=request.user).select_related('linked_asset', 'category')
    ttype = request.GET.get('type')
    if ttype in ('IN', 'OUT'):
        qs = qs.filter(transaction_type=ttype)
    total_income = Transaction.objects.filter(user=request.user, transaction_type='IN').aggregate(s=Sum('amount_toman'))['s'] or 0
    total_expense = Transaction.objects.filter(user=request.user, transaction_type='OUT').aggregate(s=Sum('amount_toman'))['s'] or 0
    return render(request, 'core/transaction_list.html', {
        'transactions': qs,
        'total_income': total_income,
        'total_expense': total_expense,
        'net': total_income - total_expense,
        'active_type': ttype,
    })


@login_required
def transaction_create(request):
    if request.method == 'POST':
        form = TransactionForm(request.user, request.POST)
        if form.is_valid():
            with db_transaction.atomic():
                tx = form.save(commit=False)
                tx.user = request.user
                tx.save()
                tx.update_linked_asset()
            messages.success(request, 'Transaction added.')
            return redirect('transaction_list')
    else:
        form = TransactionForm(request.user)
    return render(request, 'core/transaction_form.html', {'form': form, 'action': 'Add Transaction'})


@login_required
def transaction_edit(request, pk):
    tx = get_object_or_404(Transaction, pk=pk, user=request.user)
    old_linked = tx.linked_asset
    old_amount = tx.amount_toman
    old_type = tx.transaction_type
    
    if request.method == 'POST':
        form = TransactionForm(request.user, request.POST, instance=tx)
        if form.is_valid():
            with db_transaction.atomic():
                # Reverse old transaction effect
                tx.linked_asset = old_linked
                tx.amount_toman = old_amount
                tx.transaction_type = old_type
                tx.reverse_linked_asset()
                
                # Apply new transaction effect
                updated_tx = form.save()
                updated_tx.linked_asset = form.cleaned_data.get('linked_asset')
                updated_tx.amount_toman = form.cleaned_data.get('amount_toman')
                updated_tx.transaction_type = form.cleaned_data.get('transaction_type')
                updated_tx.update_linked_asset()
                updated_tx.save()
                
            messages.success(request, 'Transaction updated.')
            return redirect('transaction_list')
    else:
        form = TransactionForm(request.user, instance=tx)
    return render(request, 'core/transaction_form.html', {'form': form, 'action': 'Edit Transaction'})


@login_required
def transaction_delete(request, pk):
    tx = get_object_or_404(Transaction, pk=pk, user=request.user)
    if request.method == 'POST':
        with db_transaction.atomic():
            tx.reverse_linked_asset()
            tx.delete()
        messages.success(request, 'Transaction deleted.')
        return redirect('transaction_list')
    return render(request, 'core/confirm_delete.html', {'object': tx, 'type': 'Transaction'})


# ── Categories ───────────────────────────────────────────────────────────────

@login_required
def category_list(request):
    cats = Category.objects.filter(user=request.user)
    return render(request, 'core/category_list.html', {'categories': cats})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.user = request.user
            cat.save()
            messages.success(request, 'Category created.')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'core/category_form.html', {'form': form, 'action': 'Add Category'})


@login_required
def category_delete(request, pk):
    cat = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        cat.delete()
        messages.success(request, 'Category deleted.')
        return redirect('category_list')
    return render(request, 'core/confirm_delete.html', {'object': cat, 'type': 'Category'})