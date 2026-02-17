import logging
from celery import shared_task
from .services import MonobankService

logger = logging.getLogger(__name__)


@shared_task(name='currencies.tasks.update_currency_rates')
def update_currency_rates():
    logger.info("Starting currency rates update task")
    
    try:
        stats = MonobankService.update_rates()
        logger.info(
            f"Currency rates update completed successfully. "
            f"Updated: {stats['updated']}, Skipped: {stats['skipped']}, Errors: {stats['errors']}"
        )
        return stats
    except Exception as e:
        logger.error(f"Error in update_currency_rates task: {str(e)}")
        raise
