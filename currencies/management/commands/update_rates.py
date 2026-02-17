from django.core.management.base import BaseCommand
from currencies.services import MonobankService


class Command(BaseCommand):
    help = 'Оновлює курси валют з Monobank API'
    
    def handle(self, *args, **options):
        self.stdout.write('Початок оновлення курсів валют...')
        
        try:
            stats = MonobankService.update_rates()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nОновлення завершено успішно!\n'
                    f'Оновлено: {stats["updated"]}\n'
                    f'Пропущено: {stats["skipped"]}\n'
                    f'Помилок: {stats["errors"]}'
                )
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Помилка при оновленні курсів: {str(e)}')
            )
