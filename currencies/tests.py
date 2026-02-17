from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from unittest.mock import patch, Mock
from datetime import datetime, timedelta

from .models import Currency, ExchangeRate
from .services import MonobankService, CurrencyService


class CurrencyModelTest(TestCase):
    def setUp(self):
        self.currency = Currency.objects.create(
            currency_code_a=840,
            currency_code_b=980,
            currency_name='USD',
            is_active=True
        )
    
    def test_currency_creation(self):
        self.assertEqual(self.currency.currency_name, 'USD')
        self.assertEqual(self.currency.currency_code_a, 840)
        self.assertTrue(self.currency.is_active)
    
    def test_currency_str(self):
        self.assertEqual(str(self.currency), 'USD (840)')


class ExchangeRateModelTest(TestCase):
    def setUp(self):
        self.currency = Currency.objects.create(
            currency_code_a=840,
            currency_name='USD'
        )
        self.rate = ExchangeRate.objects.create(
            currency=self.currency,
            rate_buy=41.50,
            rate_sell=42.00,
            rate_cross=41.75,
            date=timezone.now()
        )
    
    def test_rate_creation(self):
        self.assertEqual(self.rate.rate_buy, 41.50)
        self.assertEqual(self.rate.currency, self.currency)
    
    def test_effective_rate(self):
        self.assertEqual(self.rate.effective_rate, 41.50)

        rate2 = ExchangeRate.objects.create(
            currency=self.currency,
            rate_cross=41.75,
            date=timezone.now() + timedelta(hours=1)
        )
        self.assertEqual(rate2.effective_rate, 41.75)


class MonobankServiceTest(TestCase):
    def setUp(self):
        self.currency = Currency.objects.create(
            currency_code_a=840,
            currency_name='USD',
            is_active=True
        )
    
    @patch('currencies.services.requests.get')
    def test_fetch_rates_success(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                'currencyCodeA': 840,
                'currencyCodeB': 980,
                'rateBuy': 41.50,
                'rateSell': 42.00
            }
        ]
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        rates = MonobankService.fetch_rates()
        
        self.assertEqual(len(rates), 1)
        self.assertEqual(rates[0]['currencyCodeA'], 840)
    
    @patch('currencies.services.MonobankService.fetch_rates')
    def test_update_rates(self, mock_fetch):
        mock_fetch.return_value = [
            {
                'currencyCodeA': 840,
                'currencyCodeB': 980,
                'rateBuy': 41.50,
                'rateSell': 42.00,
                'rateCross': 41.75
            }
        ]
        
        stats = MonobankService.update_rates()
        
        self.assertEqual(stats['updated'], 1)
        self.assertEqual(stats['errors'], 0)
        
        # Перевірити, що курс створено
        rate = ExchangeRate.objects.filter(currency=self.currency).first()
        self.assertIsNotNone(rate)
        self.assertEqual(float(rate.rate_buy), 41.50)


class CurrencyServiceTest(TestCase):
    def test_get_available_currencies(self):
        Currency.objects.create(
            currency_code_a=840,
            currency_name='USD'
        )
        
        available = CurrencyService.get_available_currencies()
        
        self.assertIsInstance(available, list)
        self.assertTrue(len(available) > 0)

        usd = next((c for c in available if c['currency_code'] == 'USD'), None)
        self.assertIsNotNone(usd)
        self.assertTrue(usd['is_added'])
    
    def test_add_currency(self):
        currency = CurrencyService.add_currency('EUR')
        
        self.assertIsNotNone(currency)
        self.assertEqual(currency.currency_name, 'EUR')
        self.assertEqual(currency.currency_code_a, 978)
        self.assertTrue(currency.is_active)
    
    def test_add_invalid_currency(self):
        with self.assertRaises(ValueError):
            CurrencyService.add_currency('XXX')


class CurrencyAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )

        self.currency = Currency.objects.create(
            currency_code_a=840,
            currency_name='USD',
            is_active=True
        )

        self.rate = ExchangeRate.objects.create(
            currency=self.currency,
            rate_buy=41.50,
            rate_sell=42.00,
            date=timezone.now()
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_list_currencies(self):
        response = self.client.get('/api/currencies/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['currency_name'], 'USD')
    
    def test_create_currency(self):
        data = {'currency_code': 'EUR'}
        response = self.client.post('/api/currencies/', data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['currency_name'], 'EUR')

        self.assertTrue(
            Currency.objects.filter(currency_name='EUR').exists()
        )
    
    def test_create_duplicate_currency(self):
        data = {'currency_code': 'USD'}
        response = self.client.post('/api/currencies/', data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_update_currency_status(self):
        data = {'is_active': False}
        response = self.client.patch(f'/api/currencies/{self.currency.currency_name}/', data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.currency.refresh_from_db()
        self.assertFalse(self.currency.is_active)
    
    def test_get_available_currencies(self):
        response = self.client.get('/api/currencies/available/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertTrue(len(response.data) > 0)
    
    def test_get_currency_history(self):
        for i in range(5):
            ExchangeRate.objects.create(
                currency=self.currency,
                rate_buy=41.00 + i * 0.1,
                date=timezone.now() - timedelta(days=i)
            )
        
        date_from = (timezone.now() - timedelta(days=10)).strftime('%Y-%m-%d')
        date_to = timezone.now().strftime('%Y-%m-%d')
        
        response = self.client.get(
            f'/api/currencies/{self.currency.currency_name}/history/',
            {'date_from': date_from, 'date_to': date_to}
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(len(response.data) >= 5)
    
    def test_unauthorized_access(self):
        client = APIClient()
        response = client.get('/api/currencies/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class JWTAuthenticationTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_obtain_token(self):
        data = {
            'username': 'testuser',
            'password': 'testpass123'
        }
        response = self.client.post('/api/auth/token/', data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_refresh_token(self):
        data = {
            'username': 'testuser',
            'password': 'testpass123'
        }
        token_response = self.client.post('/api/auth/token/', data)
        refresh_token = token_response.data['refresh']

        refresh_data = {'refresh': refresh_token}
        response = self.client.post('/api/auth/token/refresh/', refresh_data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
