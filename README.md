# Mini Agent Orchestrator

## Overview

A lightweight **workflow orchestrator** built with **FastAPI**, **Celery**, and **Redis**.  
It supports **DAG-based task execution**, **agent routing** (based on capability, health, and load),  
and **fault-tolerant recovery** with retries and a **Dead Letter Queue (DLQ)**.

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start Redis
docker run -p 6379:6379 redis

# 3. Start the Celery worker
celery -A celery_app.celery_app worker --loglevel=info

# 4. Run the FastAPI orchestrator
uvicorn main:app --reload
```

## YAML Workflow Example

```yaml
agents:
  - id: agent_1
    capabilities: ["ocr", "extract"]
    health: 0.95
    load: 0.20
  - id: agent_2
    capabilities: ["validate", "estimate", "approve"]
    health: 0.90
    load: 0.10

workflow:
  steps:
    - id: ocr
      assigned_agent: agent_1
    - id: extract
      after: [ocr]
    - id: validate
      after: [extract]
    - id: estimate
      after: [validate]
    - id: approve
      after: [validate]

context:
  force_fail: false # Set to true to simulate a failure in extract
```

#Demo commands

## Submit workflow

`curl -X POST "http://127.0.0.1:8000/submit/local?file_path=workflow.yaml"`

## Check worklow status

`curl http://127.0.0.1:8000/status/<run_id>`

## Simulate a forced failure

Set force_fail: true in your YAML or context, then:

`curl -X POST "http://127.0.0.1:8000/submit/local?file_path=workflow.yaml"`

## View DLQ

`curl http://127.0.0.1:8000/dlq`

## Replay failed task

`curl -X POST http://127.0.0.1:8000/dlq/replay`

### Logs Example.

When running the workflow, the orchestrator will log agent selection and task execution:

![alt text](image.png)

If a failure occurs:

![alt text](image-1.png)

## Features Summary

### Feature Description

DAG Execution Workflow built dynamically via NetworkX
Agent Routing Based on capability, health, and load
Retries Automatic Celery retries with exponential backoff
DLQ Dead-letter queue with replay mechanism
Failure Simulation force_fail flag for testing recovery
Extensible Add new tasks easily in TASK_MAP

### Health Check

`curl http://127.0.0.1:8000/health`
