from django.db import models
from django.utils import timezone


class Currency(models.Model):
    currency_code_a = models.IntegerField(
        unique=True,
        verbose_name="Код валюти A (ISO 4217)"
    )
    currency_code_b = models.IntegerField(
        default=980,  # UAH
        verbose_name="Код валюти B (ISO 4217)"
    )
    currency_name = models.CharField(
        max_length=10,
        verbose_name="Назва валюти"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Активна для моніторингу"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата створення"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата оновлення"
    )
    
    class Meta:
        verbose_name = "Валюта"
        verbose_name_plural = "Валюти"
        ordering = ['currency_name']
        indexes = [
            models.Index(fields=['currency_code_a']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.currency_name} ({self.currency_code_a})"


class ExchangeRate(models.Model):
    currency = models.ForeignKey(
        Currency,
        on_delete=models.CASCADE,
        related_name='rates',
        verbose_name="Валюта"
    )
    rate_buy = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="Курс купівлі"
    )
    rate_sell = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="Курс продажу"
    )
    rate_cross = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name="Крос-курс"
    )
    date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Дата курсу"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата створення запису"
    )
    
    class Meta:
        verbose_name = "Курс обміну"
        verbose_name_plural = "Курси обміну"
        ordering = ['-date']
        indexes = [
            models.Index(fields=['currency', '-date']),
            models.Index(fields=['-date']),
        ]
        unique_together = ['currency', 'date']
    
    def __str__(self):
        return f"{self.currency.currency_name} - {self.date.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def effective_rate(self):
        return self.rate_buy or self.rate_cross or self.rate_sell
