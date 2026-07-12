from django import forms
from django.utils import timezone
from .models import Budget
from transactions.models import Category

MONTH_CHOICES = [(i, m) for i, m in enumerate(
    ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
     'November', 'December'], start=1)]


class BudgetForm(forms.ModelForm):
    month = forms.ChoiceField(choices=MONTH_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    year = forms.IntegerField(min_value=2000, max_value=2100, widget=forms.NumberInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Budget
        fields = ('category', 'monthly_limit', 'month', 'year')
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'monthly_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['category'].queryset = Category.objects.filter(user=user, type=Category.EXPENSE)
        if not self.initial.get('year') and not self.instance.pk:
            today = timezone.localdate()
            self.fields['month'].initial = today.month
            self.fields['year'].initial = today.year

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get('category')
        month = cleaned_data.get('month')
        year = cleaned_data.get('year')
        if category and month and year and self.user is not None:
            qs = Budget.objects.filter(user=self.user, category=category, month=month, year=year)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('A budget for this category and month already exists.')
        return cleaned_data
