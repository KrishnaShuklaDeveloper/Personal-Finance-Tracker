from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from transactions.models import Transaction
from .forms import BudgetForm
from .models import Budget

MONTH_NAMES = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
               'October', 'November', 'December']


@login_required
def budget_list(request):
    user = request.user
    today = timezone.localdate()
    month = int(request.GET.get('month', today.month))
    year = int(request.GET.get('year', today.year))

    budgets = Budget.objects.filter(user=user, month=month, year=year).select_related('category')
    rows = []
    for b in budgets:
        spent = Transaction.objects.filter(
            user=user, type=Transaction.EXPENSE, category=b.category,
            date__year=year, date__month=month
        ).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        pct = float((spent / b.monthly_limit) * 100) if b.monthly_limit else 0
        rows.append({
            'budget': b,
            'spent': spent,
            'remaining': b.monthly_limit - spent,
            'percent': min(pct, 100),
            'raw_percent': pct,
            'exceeded': spent > b.monthly_limit,
        })

    years = sorted(set(Budget.objects.filter(user=user).values_list('year', flat=True)), reverse=True) or [today.year]

    return render(request, 'budgets/budget_list.html', {
        'rows': rows,
        'month': month,
        'year': year,
        'month_name': MONTH_NAMES[month],
        'months': list(enumerate(MONTH_NAMES))[1:],
        'years': years,
    })


@login_required
def budget_create(request):
    if request.method == 'POST':
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.user = request.user
            budget.save()
            messages.success(request, 'Budget created successfully.')
            return redirect('budgets:list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BudgetForm(user=request.user)
    return render(request, 'budgets/budget_form.html', {'form': form, 'title': 'Create Budget'})


@login_required
def budget_update(request, pk):
    budget = get_object_or_404(Budget, pk=pk)
    if budget.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to edit this budget.')

    if request.method == 'POST':
        form = BudgetForm(request.POST, instance=budget, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Budget updated successfully.')
            return redirect('budgets:list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = BudgetForm(instance=budget, user=request.user)
    return render(request, 'budgets/budget_form.html', {'form': form, 'title': 'Edit Budget'})


@login_required
def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk)
    if budget.user_id != request.user.id:
        return HttpResponseForbidden('You are not allowed to delete this budget.')

    if request.method == 'POST':
        budget.delete()
        messages.success(request, 'Budget deleted successfully.')
        return redirect('budgets:list')

    return render(request, 'budgets/budget_confirm_delete.html', {'budget': budget})
