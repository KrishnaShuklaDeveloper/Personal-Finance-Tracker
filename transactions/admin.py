from django.contrib import admin
from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'user', 'icon', 'created_at')
    list_filter = ('type', 'created_at')
    search_fields = ('name', 'user__username')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'category', 'amount', 'date', 'created_at')
    list_filter = ('type', 'category', 'date')
    search_fields = ('description', 'user__username', 'category__name')
    date_hierarchy = 'date'
    list_select_related = ('user', 'category')
