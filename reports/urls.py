from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_home, name='home'),
    path('monthly/', views.monthly_report, name='monthly'),
    path('annual/', views.annual_report, name='annual'),
    path('category/', views.category_report, name='category'),

    path('export/csv/', views.export_csv, name='export_csv'),
    path('export/excel/', views.export_excel, name='export_excel'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),
]
