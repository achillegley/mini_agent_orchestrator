# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import uuid
from datetime import datetime
from workflow import build_dag, run_dag
from dlq import fetch_all, pop_one
from tasks import TASK_MAP


# NEW: import Celery tasks
from tasks import ocr, extract, validate, estimate, approve
from celery import chain

app = FastAPI(title="Mini Agent Orchestrator")

RUNS: Dict[str, Dict[str, Any]] = {}

class Step(BaseModel):
    id: str
    after: List[str] = Field(default_factory=list)
    assigned_agent: str | None = None

class WorkflowSpec(BaseModel):
    steps: List[Step]

class SubmitRequest(BaseModel):
    agents: List[Dict[str, Any]] = Field(default_factory=list)  # NEW - accept agents from YAML
    workflow: WorkflowSpec
    context: Dict[str, Any] = {}

@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}


def submit(req: SubmitRequest):
    run_id = str(uuid.uuid4())
    steps = [s.model_dump() for s in req.workflow.steps]
    agents = req.dict().get("agents", [])  # <— read agents if present

    # Assign best agent if not already assigned
    from workflow import select_agent
    for s in steps:
        if "assigned_agent" not in s or not s["assigned_agent"]:
            s["assigned_agent"] = select_agent(s["id"], agents)

    # Build DAG & run
    try:
        dag = build_dag(steps)
    except ValueError as e:
        raise HTTPException(400, str(e))

    result = run_dag(dag, req.context)
    RUNS[run_id] = {
        "run_id": run_id,
        "created_at": datetime.utcnow().isoformat(),
        "status": "running",
        "celery_id": result.id if result else None,
        "context": req.context,
    }
    return {"run_id": run_id, "celery_id": result.id if result else None, "status": "running"}

@app.post("/submit/local")
def submit_local(file_path: str):
    """Load a YAML workflow from local file (as required in the test)."""
    import yaml
    with open(file_path, "r") as f:
        data = yaml.safe_load(f)
    req = SubmitRequest(**data)
    return submit(req)

@app.get("/status/{run_id}")
def status(run_id: str):
    if run_id not in RUNS:
        raise HTTPException(404, "run not found")
    run = RUNS[run_id]

    from celery.result import AsyncResult
    res = AsyncResult(run["celery_id"])
    run["status"] = res.status
    if res.ready():
        run["result"] = res.result
    return run

@app.get("/dlq")
def list_dlq():
    return fetch_all()

@app.post("/dlq/replay")
def replay_one():
    item = pop_one()
    if not item:
        return {"message": "DLQ empty"}
    task_name = item["task"]
    args, kwargs = item["args"], item["kwargs"]
    if task_name in TASK_MAP:
        TASK_MAP[task_name].apply_async(args=args, kwargs=kwargs)
        return {"message": f"Replayed {task_name}", "args": args}
    return {"message": f"Unknown task {task_name}, discarded"}