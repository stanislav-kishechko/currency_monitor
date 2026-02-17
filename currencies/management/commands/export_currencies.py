import csv
import os
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from currencies.models import Currency


class Command(BaseCommand):
    help = 'Експортує список валют з поточним курсом у CSV файл'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            help='Шлях до вихідного CSV файлу',
        )
    
    def handle(self, *args, **options):
        if options['output']:
            output_path = options['output']
        else:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            filename = f'currencies_{timestamp}.csv'
            exports_dir = os.path.join(settings.BASE_DIR, 'exports')
            os.makedirs(exports_dir, exist_ok=True)
            output_path = os.path.join(exports_dir, filename)

        currencies = Currency.objects.all().prefetch_related('rates')
        
        if not currencies.exists():
            self.stdout.write(
                self.style.WARNING('Немає валют для експорту')
            )
            return

        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'Код валюти',
                'Назва валюти',
                'ISO 4217',
                'Курс купівлі',
                'Курс продажу',
                'Крос-курс',
                'Ефективний курс',
                'Дата курсу',
                'Активна',
                'Дата створення'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            exported_count = 0
            
            for currency in currencies:
                latest_rate = currency.rates.first()
                
                row = {
                    'Код валюти': currency.currency_name,
                    'Назва валюти': currency.currency_name,
                    'ISO 4217': currency.currency_code_a,
                    'Курс купівлі': latest_rate.rate_buy if latest_rate else 'N/A',
                    'Курс продажу': latest_rate.rate_sell if latest_rate else 'N/A',
                    'Крос-курс': latest_rate.rate_cross if latest_rate else 'N/A',
                    'Ефективний курс': latest_rate.effective_rate if latest_rate else 'N/A',
                    'Дата курсу': latest_rate.date.strftime('%Y-%m-%d %H:%M:%S') if latest_rate else 'N/A',
                    'Активна': 'Так' if currency.is_active else 'Ні',
                    'Дата створення': currency.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                writer.writerow(row)
                exported_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Успішно експортовано {exported_count} валют у файл: {output_path}'
            )
        )
