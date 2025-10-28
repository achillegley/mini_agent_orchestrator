# tasks.py
import time, random
from celery_app import celery_app
from dlq import push_failed_task

def handle_failure(self, exc, task_name, args, kwargs):
    print(f"❌ {task_name} failed: {exc}")
    push_failed_task(task_name, args, kwargs, str(exc))

@celery_app.task(bind=True, max_retries=3)
def ocr(self, *args, **kwargs):
    try:
        time.sleep(1)
        return "OCR complete"
    except Exception as e:
        handle_failure(self, e, "ocr", args, kwargs)
        raise e

@celery_app.task(bind=True, max_retries=3)
def extract(self, *args, **kwargs):
    try:
        time.sleep(1)
        
        # 🔹 Check if user requested forced failure this only for demo purpose
        if kwargs.get("force_fail") is True:
            raise Exception("Forced failure (context-based) in extract")
        # normal 10% random failure again
        if random.random() < 0.1:
            raise Exception("forced Failure in extract")
        return "Data extracted"
    except Exception as e:
        handle_failure(self, e, "extract", args, kwargs)
        raise e

@celery_app.task(bind=True, max_retries=3)
def validate(self, *args, **kwargs):
    try:
        time.sleep(1)
        return "Validation OK"
    except Exception as e:
        handle_failure(self, e, "validate", args, kwargs)
        raise e

@celery_app.task(bind=True, max_retries=3)
def estimate(self, *args, **kwargs):
    try:
        time.sleep(1)
        return "Estimated project value"
    except Exception as e:
        handle_failure(self, e, "estimate", args, kwargs)
        raise e

@celery_app.task(bind=True, max_retries=3)
def approve(self, *args, **kwargs):
    try:
        time.sleep(1)
        return "Approved"
    except Exception as e:
        handle_failure(self, e, "approve", args, kwargs)
        raise e

TASK_MAP = {
    "ocr": ocr,
    "extract": extract,
    "validate": validate,
    "estimate": estimate,
    "approve": approve,
}