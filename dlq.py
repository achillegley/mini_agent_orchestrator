# dlq.py
import redis
import json

# connect to same Redis instance (DB 1 to separate from Celery traffic)
r = redis.Redis(host="localhost", port=6379, db=1, decode_responses=True)
DLQ_KEY = "agent_orchestrator:dlq"

def push_failed_task(task_name, args, kwargs, reason):
    """Push a failed task into DLQ list"""
    payload = {
        "task": task_name,
        "args": args,
        "kwargs": kwargs,
        "reason": reason,
    }
    print(f"📥 DLQ push: {payload}")   # add this line
    r.rpush(DLQ_KEY, json.dumps(payload))


def fetch_all():
    """Return all DLQ items"""
    items = r.lrange(DLQ_KEY, 0, -1)
    return [json.loads(i) for i in items]

def pop_one():
    """Pop one failed task for replay"""
    raw = r.lpop(DLQ_KEY)
    if raw:
        return json.loads(raw)
    return None
