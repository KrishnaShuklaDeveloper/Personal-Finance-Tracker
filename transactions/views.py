import json
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum, Q
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone

from budgets.models import Budget
from .forms import TransactionForm, CategoryForm, TransactionFilterForm
from .models import Transaction, Category

MONTH_NAMES = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def error_404(request, exception):
    return render(request, '404.html', status=404)


def _create_default_categories(user):
    """Seed a brand-new user with a sensible default set of categories."""
    income_defaults = ['Salary', 'Freelance', 'Business', 'Investment', 'Bonus', 'Others']
    expense_defaults = ['Food', 'Travel', 'Shopping', 'Medical', 'Rent', 'Bills',
                         'Entertainment', 'Education', 'Fuel', 'Others']
    for name in income_defaults:
        Category.objects.get_or_create(user=user, name=name, type=Category.INCOME)
    for name in expense_defaults:
        Category.objects.get_or_create(user=user, name=name, type=Category.EXPENSE)


@login_required
def dashboard(request):
    user = request.user

    if not Category.objects.filter(user=user).exists():
        _create_default_categories(user)

    today = timezone.localdate()
    qs = Transaction.objects.filter(user=user)

    total_income = qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    total_expense = qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    total_savings = total_income - total_expense

    month_qs = qs.filter(date__year=today.year, date__month=today.month)
    current_month_income = month_qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    current_month_expense = month_qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    current_month_net = current_month_income - current_month_expense

    # Last 6 months trend (income vs expense)
    months_labels, income_series, expense_series = [], [], []
    y, m = today.year, today.month
    period = []
    for _ in range(6):
        period.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    period.reverse()
    for (yr, mo) in period:
        months_labels.append(f"{MONTH_NAMES[mo]} {yr}")
        m_qs = qs.filter(date__year=yr, date__month=mo)
        income_series.append(float(m_qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or 0))
        expense_series.append(float(m_qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or 0))

    # Category-wise pie chart (current month expenses)
    cat_breakdown = (month_qs.filter(type=Transaction.EXPENSE)
                      .values('category__name').annotate(total=Sum('amount')).order_by('-total'))
    pie_labels = [c['category__name'] or 'Uncategorized' for c in cat_breakdown]
    pie_values = [float(c['total']) for c in cat_breakdown]

    # Budget status for the current month
    budgets = Budget.objects.filter(user=user, month=today.month, year=today.year).select_related('category')
    budget_status = []
    any_exceeded = False
    for b in budgets:
        spent = month_qs.filter(type=Transaction.EXPENSE, category=b.category).aggregate(
            s=Sum('amount'))['s'] or Decimal('0')
        pct = float((spent / b.monthly_limit) * 100) if b.monthly_limit else 0
        exceeded = spent > b.monthly_limit
        if exceeded:
            any_exceeded = True
        budget_status.append({
            'category': b.category.name if b.category else 'Uncategorized',
            'limit': b.monthly_limit,
            'spent': spent,
            'remaining': b.monthly_limit - spent,
            'percent': min(pct, 100),
            'raw_percent': pct,
            'exceeded': exceeded,
        })

    recent_transactions = qs.select_related('category')[:8]

    from django.conf import settings as dj_settings
    large_threshold = dj_settings.LARGE_EXPENSE_THRESHOLD
    large_expense = month_qs.filter(type=Transaction.EXPENSE, amount__gte=large_threshold).exists()

    # Monthly reminder: nudge the user if they haven't logged anything in the last 3 days
    last_txn = qs.order_by('-date').first()
    monthly_reminder = None
    if last_txn is None:
        monthly_reminder = "You haven't added any transactions yet. Start tracking your income and expenses today!"
    elif (today - last_txn.date).days >= 3:
        monthly_reminder = f"You haven't logged a transaction since {last_txn.date.strftime('%d %b %Y')}. Don't forget to keep your records up to date!"

    context = {
        'total_income': total_income,
        'total_expense': total_expense,
        'total_savings': total_savings,
        'current_month_income': current_month_income,
        'current_month_expense': current_month_expense,
        'current_month_net': current_month_net,
        'recent_transactions': recent_transactions,
        'budget_status': budget_status,
        'any_exceeded': any_exceeded,
        'large_expense': large_expense,
        'monthly_reminder': monthly_reminder,
        'months_labels': json.dumps(months_labels),
        'income_series': json.dumps(income_series),
        'expense_series': json.dumps(expense_series),
        'pie_labels': json.dumps(pie_labels),
        'pie_values': json.dumps(pie_values),
        'current_month_name': f"{MONTH_NAMES[today.month]} {today.year}",
    }
    return render(request, 'transactions/dashboard.html', context)


@login_required
def transaction_list(request):
    user = request.user
    qs = Transaction.objects.filter(user=user).select_related('category')

    years = list(Transaction.objects.filter(user=user).dates('date', 'year').values_list('date__year', flat=True))
    years = sorted(set(years), reverse=True) or [timezone.localdate().year]

    form = TransactionFilterForm(request.GET or None, user=user, years=years)
    if form.is_valid():
        q = form.cleaned_data.get('q')
        month = form.cleaned_data.get('month')
        year = form.cleaned_data.get('year')
        category = form.cleaned_data.get('category')
        ttype = form.cleaned_data.get('type')
        sort = form.cleaned_data.get('sort') or '-date'

        if q:
            qs = qs.filter(
                Q(description__icontains=q) | Q(category__name__icontains=q) | Q(amount__icontains=q)
            )
        if month:
            qs = qs.filter(date__month=month)
        if year:
            qs = qs.filter(date__year=year)
        if category:
            qs = qs.filter(category_id=category)
        if ttype:
            qs = qs.filter(type=ttype)
        qs = qs.order_by(sort)
    else:
        qs = qs.order_by('-date')

    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'transactions/transaction_list.html', {
        'page_obj': page_obj,
        'form': form,
        'total_count': paginator.count,
    })


@login_required
def transaction_create(request):
    initial = {}
    ttype = request.GET.get('type')
    if ttype in (Transaction.INCOME, Transaction.EXPENSE):
        initial['type'] = ttype

    if request.method == 'POST':
        form = TransactionForm(request.POST, user=request.user)
        if form.is_valid():
            txn = form.save(commit=False)
            txn.user = request.user
            txn.save()
            messages.success(request, 'Transaction added successfully.')
            from django.conf import settings as dj_settings
            if txn.type == Transaction.EXPENSE and txn.amount >= dj_settings.LARGE_EXPENSE_THRESHOLD:
                messages.warning(request, f'Heads up: this is a large expense of {txn.amount}.')
            return redirect('transactions:list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TransactionForm(user=request.user, initial=initial)

    return render(request, 'transactions/transaction_form.html', {'form': form, 'title': 'Add Transaction'})


@login_required
def transaction_update(request, pk):
    txn = get_object_or_404(Transaction, pk=pk)
    if txn.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to edit this transaction.')

    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=txn, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Transaction updated successfully.')
            return redirect('transactions:list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TransactionForm(instance=txn, user=request.user)

    return render(request, 'transactions/transaction_form.html', {'form': form, 'title': 'Edit Transaction'})


@login_required
def transaction_delete(request, pk):
    txn = get_object_or_404(Transaction, pk=pk)
    if txn.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to delete this transaction.')

    if request.method == 'POST':
        txn.delete()
        messages.success(request, 'Transaction deleted successfully.')
        return redirect('transactions:list')

    return render(request, 'transactions/transaction_confirm_delete.html', {'transaction': txn})


@login_required
def transaction_detail(request, pk):
    txn = get_object_or_404(Transaction, pk=pk)
    if txn.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to view this transaction.')
    return render(request, 'transactions/transaction_detail.html', {'transaction': txn})


# ---------------------------------------------------------------------------
# Category management
# ---------------------------------------------------------------------------

@login_required
def category_list(request):
    categories = Category.objects.filter(user=request.user).order_by('type', 'name')
    return render(request, 'transactions/category_list.html', {'categories': categories})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.user = request.user
            try:
                cat.save()
                messages.success(request, 'Category created successfully.')
                return redirect('transactions:category_list')
            except Exception:
                messages.error(request, 'A category with this name and type already exists.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm(user=request.user)
    return render(request, 'transactions/category_form.html', {'form': form, 'title': 'Add Category'})


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to edit this category.')

    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully.')
            return redirect('transactions:category_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm(instance=category, user=request.user)
    return render(request, 'transactions/category_form.html', {'form': form, 'title': 'Edit Category'})


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to delete this category.')

    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully.')
        return redirect('transactions:category_list')

    return render(request, 'transactions/category_confirm_delete.html', {'category': category})


@login_required
def search(request):
    """Global search across description, category name, amount and date."""
    query = request.GET.get('q', '').strip()
    results = Transaction.objects.none()
    if query:
        results = Transaction.objects.filter(user=request.user).filter(
            Q(description__icontains=query) |
            Q(category__name__icontains=query) |
            Q(amount__icontains=query) |
            Q(date__icontains=query)
        ).select_related('category')[:100]
    return render(request, 'transactions/search_results.html', {'query': query, 'results': results})
