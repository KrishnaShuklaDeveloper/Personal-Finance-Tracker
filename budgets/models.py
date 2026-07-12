from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from transactions.models import Category


class Budget(models.Model):
    """A monthly spending limit set by a user for a given expense category."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='budgets',
                                  limit_choices_to={'type': 'expense'})
    monthly_limit = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    year = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-year', '-month', 'category__name']
        unique_together = ('user', 'category', 'month', 'year')

    def __str__(self):
        return f"{self.category.name} budget for {self.month}/{self.year}"
