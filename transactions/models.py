from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse


class Category(models.Model):
    """A user-defined income or expense category."""
    INCOME = 'income'
    EXPENSE = 'expense'
    TYPE_CHOICES = [
        (INCOME, 'Income'),
        (EXPENSE, 'Expense'),
    ]

    ICON_CHOICES = {
        'Salary': 'bi-cash-coin', 'Freelance': 'bi-briefcase', 'Business': 'bi-building',
        'Investment': 'bi-graph-up-arrow', 'Bonus': 'bi-gift', 'Food': 'bi-egg-fried',
        'Travel': 'bi-airplane', 'Shopping': 'bi-bag', 'Medical': 'bi-heart-pulse',
        'Rent': 'bi-house-door', 'Bills': 'bi-receipt', 'Entertainment': 'bi-film',
        'Education': 'bi-book', 'Fuel': 'bi-fuel-pump', 'Others': 'bi-three-dots',
    }

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    icon = models.CharField(max_length=40, blank=True, default='bi-tag')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('user', 'name', 'type')
        verbose_name_plural = 'Categories'

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"

    def save(self, *args, **kwargs):
        if not self.icon:
            self.icon = self.ICON_CHOICES.get(self.name, 'bi-tag')
        super().save(*args, **kwargs)


class Transaction(models.Model):
    """A single income or expense entry belonging to a user."""
    INCOME = 'income'
    EXPENSE = 'expense'
    TYPE_CHOICES = [
        (INCOME, 'Income'),
        (EXPENSE, 'Expense'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='transactions')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    description = models.CharField(max_length=255, blank=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['user', 'type']),
        ]

    def __str__(self):
        return f"{self.get_type_display()} - {self.amount} on {self.date}"

    def get_absolute_url(self):
        return reverse('transactions:detail', kwargs={'pk': self.pk})
