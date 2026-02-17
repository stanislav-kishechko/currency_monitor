import requests
import logging
from django.conf import settings
from django.utils import timezone
from .models import Currency, ExchangeRate

logger = logging.getLogger(__name__)

CURRENCY_CODES = {
    840: 'USD',
    978: 'EUR',
    826: 'GBP',
    985: 'PLN',
    203: 'CZK',
    756: 'CHF',
    124: 'CAD',
    36: 'AUD',
    392: 'JPY',
    156: 'CNY',
    949: 'TRY',
    376: 'ILS',
    784: 'AED',
    981: 'GEL',
    398: 'KZT',
    860: 'UZS',
}


class MonobankService:
    @staticmethod
    def fetch_rates():
        try:
            response = requests.get(
                settings.MONOBANK_API_URL,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Successfully fetched {len(data)} currency rates from Monobank API")
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching rates from Monobank API: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in fetch_rates: {str(e)}")
            raise
    
    @staticmethod
    def update_rates():
        """
        Оновити курси валют для активних валют
        
        Returns:
            dict: Статистика оновлення
        """
        stats = {
            'updated': 0,
            'skipped': 0,
            'errors': 0
        }
        
        try:
            rates_data = MonobankService.fetch_rates()

            active_currencies = Currency.objects.filter(is_active=True)
            active_codes = set(active_currencies.values_list('currency_code_a', flat=True))
            
            current_time = timezone.now()
            
            for rate_item in rates_data:
                currency_code_a = rate_item.get('currencyCodeA')
                currency_code_b = rate_item.get('currencyCodeB')

                if currency_code_b != 980:
                    continue

                if currency_code_a not in active_codes:
                    stats['skipped'] += 1
                    continue
                
                try:
                    currency = Currency.objects.get(currency_code_a=currency_code_a)

                    rate, created = ExchangeRate.objects.update_or_create(
                        currency=currency,
                        date=current_time.replace(second=0, microsecond=0),
                        defaults={
                            'rate_buy': rate_item.get('rateBuy'),
                            'rate_sell': rate_item.get('rateSell'),
                            'rate_cross': rate_item.get('rateCross'),
                        }
                    )
                    
                    stats['updated'] += 1
                    action = "Created" if created else "Updated"
                    logger.info(
                        f"{action} rate for {currency.currency_name}: "
                        f"buy={rate.rate_buy}, sell={rate.rate_sell}, cross={rate.rate_cross}"
                    )
                    
                except Currency.DoesNotExist:
                    logger.warning(f"Currency with code {currency_code_a} not found in database")
                    stats['errors'] += 1
                except Exception as e:
                    logger.error(f"Error updating rate for currency {currency_code_a}: {str(e)}")
                    stats['errors'] += 1
            
            logger.info(f"Rate update completed. Stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"Error in update_rates: {str(e)}")
            stats['errors'] += 1
            return stats


class CurrencyService:
    @staticmethod
    def get_available_currencies():
        existing_codes = set(
            Currency.objects.values_list('currency_code_a', flat=True)
        )
        
        available = []
        for code_a, code_name in CURRENCY_CODES.items():
            available.append({
                'currency_code': code_name,
                'currency_code_a': code_a,
                'currency_name': code_name,
                'is_added': code_a in existing_codes
            })
        
        return sorted(available, key=lambda x: x['currency_code'])
    
    @staticmethod
    def add_currency(currency_code):
        currency_code = currency_code.upper()

        code_a = None
        for code, name in CURRENCY_CODES.items():
            if name == currency_code:
                code_a = code
                break
        
        if code_a is None:
            raise ValueError(f"Currency code {currency_code} is not supported")

        currency, created = Currency.objects.get_or_create(
            currency_code_a=code_a,
            defaults={
                'currency_code_b': 980,  # UAH
                'currency_name': currency_code,
                'is_active': True
            }
        )
        
        if not created:
            logger.info(f"Currency {currency_code} already exists")
        else:
            logger.info(f"Currency {currency_code} created successfully")
        
        return currency
