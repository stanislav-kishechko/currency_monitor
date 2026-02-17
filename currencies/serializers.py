from rest_framework import serializers
from .models import Currency, ExchangeRate


class ExchangeRateSerializer(serializers.ModelSerializer):
    effective_rate = serializers.DecimalField(
        max_digits=10,
        decimal_places=4,
        read_only=True,
        help_text="Effective exchange rate (priority: buy > cross > sell)"
    )
    
    class Meta:
        model = ExchangeRate
        fields = [
            'id',
            'rate_buy',
            'rate_sell',
            'rate_cross',
            'effective_rate',
            'date',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'effective_rate']


class CurrencySerializer(serializers.ModelSerializer):
    latest_rate = serializers.SerializerMethodField(
        help_text="Latest exchange rate information for this currency"
    )
    
    class Meta:
        model = Currency
        fields = [
            'id',
            'currency_code_a',
            'currency_code_b',
            'currency_name',
            'is_active',
            'latest_rate',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'latest_rate']
    
    def get_latest_rate(self, obj):
        latest = obj.rates.first()
        if latest:
            return {
                'rate_buy': latest.rate_buy,
                'rate_sell': latest.rate_sell,
                'rate_cross': latest.rate_cross,
                'effective_rate': latest.effective_rate,
                'date': latest.date
            }
        return None


class CurrencyCreateSerializer(serializers.Serializer):
    currency_code = serializers.CharField(
        max_length=3,
        help_text="Currency code (e.g., USD, EUR, GBP)"
    )
    
    def validate_currency_code(self, value):
        """Validate currency code"""
        value = value.upper()

        currency_codes = {
            'USD': 840,
            'EUR': 978,
            'GBP': 826,
            'PLN': 985,
            'CZK': 203,
            'CHF': 756,
            'CAD': 124,
            'AUD': 36,
            'JPY': 392,
            'CNY': 156,
            'TRY': 949,
            'ILS': 376,
            'AED': 784,
            'GEL': 981,
            'KZT': 398,
            'UZS': 860,
        }
        
        if value not in currency_codes:
            raise serializers.ValidationError(
                f"Currency {value} is not supported. "
                f"Available currencies: {', '.join(currency_codes.keys())}"
            )
        
        currency_code_a = currency_codes[value]

        if Currency.objects.filter(currency_code_a=currency_code_a).exists():
            raise serializers.ValidationError(
                f"Currency {value} is already being tracked"
            )
        
        return value


class CurrencyUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ['is_active']


class ExchangeRateHistorySerializer(serializers.ModelSerializer):
    currency_name = serializers.CharField(
        source='currency.currency_name',
        read_only=True,
        help_text="Currency code (e.g., USD, EUR)"
    )
    effective_rate = serializers.DecimalField(
        max_digits=10,
        decimal_places=4,
        read_only=True,
        help_text="Effective exchange rate"
    )
    
    class Meta:
        model = ExchangeRate
        fields = [
            'id',
            'currency_name',
            'rate_buy',
            'rate_sell',
            'rate_cross',
            'effective_rate',
            'date'
        ]
        read_only_fields = ['id', 'currency_name', 'effective_rate']


class AvailableCurrencySerializer(serializers.Serializer):
    currency_code = serializers.CharField(
        help_text="Currency code (e.g., USD, EUR)"
    )
    currency_code_a = serializers.IntegerField(
        help_text="ISO 4217 numeric currency code"
    )
    currency_name = serializers.CharField(
        help_text="Currency display name"
    )
    is_added = serializers.BooleanField(
        help_text="Whether the currency is already being tracked"
    )
