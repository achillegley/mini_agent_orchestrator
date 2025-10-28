# workflow.py
import networkx as nx
from tasks import TASK_MAP
from celery import chain, group

def select_agent(task_id, agents):
    """Select the best agent for a given task."""
    eligible = [a for a in agents if task_id in a.get("capabilities", [])]
    if not eligible:
        return None
    # Prefer high health and low load
    best = sorted(eligible, key=lambda a: (-a["health"], a["load"]))[0]
    print(f" Selected agent {best['id']} for task {task_id}")
    return best["id"]

def build_dag(steps):
    dag = nx.DiGraph()
    for s in steps:
        dag.add_node(s["id"])
        for dep in s.get("after", []):
            dag.add_edge(dep, s["id"])
    if not nx.is_directed_acyclic_graph(dag):
        raise ValueError("Workflow contains cycles")
    return dag

def run_dag(dag, context=None):
    context = context or {}
    layers = list(nx.topological_generations(dag))
    chain_list = []

    for layer in layers:
        tasks_in_layer = [TASK_MAP[t].s(**context) for t in layer if t in TASK_MAP]
        if tasks_in_layer:
            chain_list.append(group(tasks_in_layer))

    if not chain_list:
        return None

    return chain(*chain_list).apply_async()
