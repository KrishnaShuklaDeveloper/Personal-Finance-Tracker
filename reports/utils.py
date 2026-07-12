"""Helper functions that build report datasets shared by the HTML, CSV, Excel and PDF views."""
from decimal import Decimal
from django.db.models import Sum
from transactions.models import Transaction

MONTH_NAMES = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
               'October', 'November', 'December']


def monthly_report_data(user, month, year):
    qs = Transaction.objects.filter(user=user, date__year=year, date__month=month).select_related('category')
    income = qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    expense = qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    by_category = (qs.filter(type=Transaction.EXPENSE).values('category__name')
                   .annotate(total=Sum('amount')).order_by('-total'))
    return {
        'transactions': qs,
        'income': income,
        'expense': expense,
        'net': income - expense,
        'by_category': list(by_category),
        'label': f"{MONTH_NAMES[month]} {year}",
    }


def annual_report_data(user, year):
    qs = Transaction.objects.filter(user=user, date__year=year).select_related('category')
    income = qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or Decimal('0')
    expense = qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or Decimal('0')

    monthly_breakdown = []
    for m in range(1, 13):
        m_qs = qs.filter(date__month=m)
        m_income = m_qs.filter(type=Transaction.INCOME).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        m_expense = m_qs.filter(type=Transaction.EXPENSE).aggregate(s=Sum('amount'))['s'] or Decimal('0')
        monthly_breakdown.append({'month': MONTH_NAMES[m], 'income': m_income, 'expense': m_expense,
                                   'net': m_income - m_expense})

    return {
        'transactions': qs,
        'income': income,
        'expense': expense,
        'net': income - expense,
        'monthly_breakdown': monthly_breakdown,
        'label': str(year),
    }


def category_report_data(user, start_date=None, end_date=None):
    qs = Transaction.objects.filter(user=user)
    if start_date:
        qs = qs.filter(date__gte=start_date)
    if end_date:
        qs = qs.filter(date__lte=end_date)

    income_cats = (qs.filter(type=Transaction.INCOME).values('category__name')
                   .annotate(total=Sum('amount')).order_by('-total'))
    expense_cats = (qs.filter(type=Transaction.EXPENSE).values('category__name')
                    .annotate(total=Sum('amount')).order_by('-total'))
    return {
        'income_categories': list(income_cats),
        'expense_categories': list(expense_cats),
        'transactions': qs.select_related('category'),
    }
