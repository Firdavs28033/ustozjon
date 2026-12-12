from celery import shared_task

from . import privacy


@shared_task(name="ustozjon.identity.tasks.build_export", ignore_result=True, acks_late=True)
def build_export(data_request_id: int) -> None:
    privacy.complete_export(data_request_id)


@shared_task(name="ustozjon.identity.tasks.process_due_data_requests", ignore_result=True)
def process_due_data_requests() -> dict[str, int]:
    return privacy.process_due()
