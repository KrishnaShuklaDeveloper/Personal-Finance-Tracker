from django import forms
from .models import Transaction, Category


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ('type', 'category', 'amount', 'description', 'date')
        widgets = {
            'type': forms.Select(attrs={'class': 'form-select', 'id': 'id_type'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Grocery shopping at BigBasket'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['category'].queryset = Category.objects.filter(user=user)
        # If a type was posted, narrow the category dropdown to match
        data_type = self.data.get('type') if self.data else getattr(self.instance, 'type', None)
        if user is not None and data_type:
            self.fields['category'].queryset = Category.objects.filter(user=user, type=data_type)

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError('Amount must be greater than zero.')
        return amount

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get('category')
        ttype = cleaned_data.get('type')
        if category and ttype and category.type != ttype:
            self.add_error('category', 'Selected category does not match the transaction type.')
        return cleaned_data


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'type')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Groceries'}),
            'type': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        return name


class TransactionFilterForm(forms.Form):
    """Non-model form used to drive the filter bar on the transaction list page."""
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Search description, category, or amount...'}))
    month = forms.ChoiceField(required=False, choices=[('', 'All Months')] + [(str(i), m) for i, m in enumerate(
        ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December'], start=1)], widget=forms.Select(attrs={'class': 'form-select'}))
    year = forms.ChoiceField(required=False, choices=[], widget=forms.Select(attrs={'class': 'form-select'}))
    category = forms.ChoiceField(required=False, choices=[], widget=forms.Select(attrs={'class': 'form-select'}))
    type = forms.ChoiceField(required=False, choices=[('', 'All Types'), ('income', 'Income'), ('expense', 'Expense')],
                              widget=forms.Select(attrs={'class': 'form-select'}))
    sort = forms.ChoiceField(required=False, choices=[
        ('-date', 'Date (Newest first)'), ('date', 'Date (Oldest first)'),
        ('-amount', 'Amount (High to Low)'), ('amount', 'Amount (Low to High)'),
    ], widget=forms.Select(attrs={'class': 'form-select'}))

    def __init__(self, *args, user=None, years=None, **kwargs):
        super().__init__(*args, **kwargs)
        year_choices = [('', 'All Years')] + [(str(y), str(y)) for y in (years or [])]
        self.fields['year'].choices = year_choices
        if user is not None:
            cats = Category.objects.filter(user=user).values_list('id', 'name')
            self.fields['category'].choices = [('', 'All Categories')] + [(str(i), n) for i, n in cats]
