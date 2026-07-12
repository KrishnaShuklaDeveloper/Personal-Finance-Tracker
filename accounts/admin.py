from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'currency', 'monthly_income_goal', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone_number')
    list_filter = ('currency', 'created_at')
