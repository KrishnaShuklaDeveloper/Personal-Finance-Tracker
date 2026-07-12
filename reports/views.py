import csv
import io

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .utils import monthly_report_data, annual_report_data, category_report_data, MONTH_NAMES

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer


@login_required
def reports_home(request):
    today = timezone.localdate()
    years = list(range(today.year - 5, today.year + 1))
    return render(request, 'reports/reports_home.html', {
        'today': today,
        'years': years,
        'months': list(enumerate(MONTH_NAMES))[1:],
    })


@login_required
def monthly_report(request):
    today = timezone.localdate()
    month = int(request.GET.get('month', today.month))
    year = int(request.GET.get('year', today.year))
    data = monthly_report_data(request.user, month, year)
    data.update({'month': month, 'year': year, 'months': list(enumerate(MONTH_NAMES))[1:],
                 'years': list(range(today.year - 5, today.year + 1))})
    return render(request, 'reports/monthly_report.html', data)


@login_required
def annual_report(request):
    today = timezone.localdate()
    year = int(request.GET.get('year', today.year))
    data = annual_report_data(request.user, year)
    data.update({'year': year, 'years': list(range(today.year - 5, today.year + 1))})
    return render(request, 'reports/annual_report.html', data)


@login_required
def category_report(request):
    start_date = request.GET.get('start_date') or None
    end_date = request.GET.get('end_date') or None
    data = category_report_data(request.user, start_date, end_date)
    data.update({'start_date': start_date, 'end_date': end_date})
    return render(request, 'reports/category_report.html', data)


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------

def _transactions_rows(transactions):
    header = ['Date', 'Type', 'Category', 'Description', 'Amount']
    rows = [header]
    for t in transactions:
        rows.append([
            t.date.strftime('%Y-%m-%d'), t.get_type_display(),
            t.category.name if t.category else 'Uncategorized', t.description, float(t.amount)
        ])
    return rows


@login_required
def export_csv(request):
    report_type = request.GET.get('type', 'monthly')
    today = timezone.localdate()

    if report_type == 'annual':
        year = int(request.GET.get('year', today.year))
        data = annual_report_data(request.user, year)
        filename = f'annual_report_{year}.csv'
    else:
        month = int(request.GET.get('month', today.month))
        year = int(request.GET.get('year', today.year))
        data = monthly_report_data(request.user, month, year)
        filename = f'monthly_report_{MONTH_NAMES[month]}_{year}.csv'

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    for row in _transactions_rows(data['transactions']):
        writer.writerow(row)
    writer.writerow([])
    writer.writerow(['Total Income', float(data['income'])])
    writer.writerow(['Total Expense', float(data['expense'])])
    writer.writerow(['Net Savings', float(data['net'])])
    return response


@login_required
def export_excel(request):
    report_type = request.GET.get('type', 'monthly')
    today = timezone.localdate()

    if report_type == 'annual':
        year = int(request.GET.get('year', today.year))
        data = annual_report_data(request.user, year)
        filename = f'annual_report_{year}.xlsx'
    else:
        month = int(request.GET.get('month', today.month))
        year = int(request.GET.get('year', today.year))
        data = monthly_report_data(request.user, month, year)
        filename = f'monthly_report_{MONTH_NAMES[month]}_{year}.xlsx'

    rows = _transactions_rows(data['transactions'])
    df = pd.DataFrame(rows[1:], columns=rows[0])

    summary_df = pd.DataFrame([
        ['Total Income', float(data['income'])],
        ['Total Expense', float(data['expense'])],
        ['Net Savings', float(data['net'])],
    ], columns=['Metric', 'Value'])

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Transactions', index=False)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
    buffer.seek(0)

    response = HttpResponse(
        buffer.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def export_pdf(request):
    report_type = request.GET.get('type', 'monthly')
    today = timezone.localdate()

    if report_type == 'annual':
        year = int(request.GET.get('year', today.year))
        data = annual_report_data(request.user, year)
        title = f'Annual Report - {year}'
        filename = f'annual_report_{year}.pdf'
    else:
        month = int(request.GET.get('month', today.month))
        year = int(request.GET.get('year', today.year))
        data = monthly_report_data(request.user, month, year)
        title = f"Monthly Report - {MONTH_NAMES[month]} {year}"
        filename = f'monthly_report_{MONTH_NAMES[month]}_{year}.pdf'

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles['Title']), Spacer(1, 0.3 * cm),
                Paragraph(f"Generated for: {request.user.get_full_name() or request.user.username}", styles['Normal']),
                Spacer(1, 0.5 * cm)]

    summary_table = Table([
        ['Total Income', f"{data['income']:.2f}"],
        ['Total Expense', f"{data['expense']:.2f}"],
        ['Net Savings', f"{data['net']:.2f}"],
    ], colWidths=[8 * cm, 8 * cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f1f3f5')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    elements += [summary_table, Spacer(1, 0.7 * cm)]

    elements.append(Paragraph('Transactions', styles['Heading2']))
    rows = _transactions_rows(data['transactions'])
    table = Table(rows, colWidths=[3 * cm, 2.5 * cm, 3.5 * cm, 5 * cm, 3 * cm], repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('PADDING', (0, 0), (-1, -1), 4),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
