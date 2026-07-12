"""
Root URL configuration for the Personal Finance Tracker project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = 'Personal Finance Tracker Administration'
admin.site.site_title = 'Finance Tracker Admin'
admin.site.index_title = 'Manage Users, Transactions, Budgets & Categories'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('transactions.urls')),
    path('budgets/', include('budgets.urls')),
    path('reports/', include('reports.urls')),
]

handler404 = 'transactions.views.error_404'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
