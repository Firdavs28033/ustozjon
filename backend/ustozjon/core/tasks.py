from celery import shared_task

from . import services


@shared_task(name="ustozjon.core.tasks.dispatch_outbox", ignore_result=True)
def dispatch_outbox() -> int:
    return services.dispatch_pending()
