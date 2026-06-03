import asyncio, uuid
from datetime import datetime
from app.db.redis_client import publish, workflow_log_channel, global_log_channel
from app.runtime.agent_runner import run_agent

async def _log(workflow_id, run_id, event_type, data):
    payload = {"workflow_id": workflow_id, "run_id": run_id, "event_type": event_type,
               "timestamp": datetime.utcnow().isoformat(), **data}
    await publish(workflow_log_channel(workflow_id), payload)
    await publish(global_log_channel(), payload)

def check_condition(condition, context):
    if not condition:
        return True
    if condition.startswith("contains:"):
        return condition[9:].strip().lower() in context.lower()
    if condition.startswith("not_contains:"):
        return condition[13:].strip().lower() not in context.lower()
    return True

async def run_workflow(*, workflow_id, workflow_run_id, graph, input_text,
                       agents_map, max_iterations=10, timeout_seconds=300):
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    edges = graph.get("edges", [])

    await _log(workflow_id, workflow_run_id, "workflow_start", {"input": input_text[:200]})

    entry = next((n for n in nodes.values() if n.get("type") == "input"), None)
    if not entry:
        entry = list(nodes.values())[0] if nodes else None
    if not entry:
        return {"output": "No nodes", "tokens_used": 0, "cost_usd": 0.0, "node_results": {}}

    context = input_text
    node_results = {}
    total_tokens = 0
    total_cost = 0.0
    visited = set()
    current_id = entry["id"]
    iteration = 0

    while current_id and iteration < max_iterations:
        if current_id in visited:
            break
        visited.add(current_id)
        iteration += 1

        node = nodes.get(current_id)
        if not node:
            break

        node_type = node.get("type", "agent")
        await _log(workflow_id, workflow_run_id, "node_enter", {
            "node_id": current_id, "node_type": node_type, "label": node.get("label", current_id)
        })

        if node_type in ("input", "start"):
            node_results[current_id] = {"output": context}

        elif node_type in ("output", "end"):
            node_results[current_id] = {"output": context}
            await _log(workflow_id, workflow_run_id, "workflow_complete", {"output": context[:300]})
            break

        elif node_type == "agent":
            agent_id = node.get("agent_id")
            agent = agents_map.get(agent_id)
            if not agent:
                node_results[current_id] = {"error": f"Agent {agent_id} not found"}
                break
            try:
                result = await asyncio.wait_for(
                    run_agent(
                        agent_id=agent.id, run_id=str(uuid.uuid4()),
                        system_prompt=agent.system_prompt, user_input=context,
                        provider=agent.provider, model=agent.model,
                        tools=agent.tools or [], max_tokens=agent.max_tokens_per_run,
                        max_iterations=5,
                    ),
                    timeout=min(timeout_seconds, 120),
                )
                context = result["output"]
                total_tokens += result["tokens_used"]
                total_cost += result["cost_usd"]
                node_results[current_id] = result
                await _log(workflow_id, workflow_run_id, "node_complete", {
                    "node_id": current_id, "agent": agent.name,
                    "output": context[:200], "tokens": result["tokens_used"]
                })
            except Exception as e:
                node_results[current_id] = {"error": str(e)}
                await _log(workflow_id, workflow_run_id, "node_error", {"node_id": current_id, "error": str(e)})
                break

        outgoing = [e for e in edges if e["source"] == current_id]
        current_id = None
        for edge in outgoing:
            if check_condition(edge.get("condition"), context):
                current_id = edge["target"]
                break

    return {"output": context, "tokens_used": total_tokens, "cost_usd": round(total_cost, 6), "node_results": node_results}