from fastapi import APIRouter

router = APIRouter(prefix="/templates", tags=["templates"])

TEMPLATES = [
    {
        "id": "research-summarize",
        "name": "Research + Summarize",
        "description": "One agent searches the web, a second condenses the findings.",
        "graph": {
            "nodes": [
                {"id": "start", "type": "input", "label": "Input", "position": {"x": 100, "y": 200}},
                {"id": "researcher", "type": "agent", "label": "Researcher",
                 "agent_config": {"role": "researcher", "tools": ["web_search"], "system_prompt": "You are a research assistant. Search the web for information about the given topic and return detailed findings."},
                 "position": {"x": 350, "y": 200}},
                {"id": "summarizer", "type": "agent", "label": "Summarizer",
                 "agent_config": {"role": "summarizer", "tools": [], "system_prompt": "You are a summarizer. Take the research findings provided and write a clear, concise summary in 3-5 bullet points."},
                 "position": {"x": 600, "y": 200}},
                {"id": "end", "type": "output", "label": "Output", "position": {"x": 850, "y": 200}},
            ],
            "edges": [
                {"id": "e1", "source": "start", "target": "researcher"},
                {"id": "e2", "source": "researcher", "target": "summarizer"},
                {"id": "e3", "source": "summarizer", "target": "end"},
            ],
        },
    },
    {
        "id": "triage-respond",
        "name": "Triage + Respond",
        "description": "A classifier routes requests to an urgent or standard handler.",
        "graph": {
            "nodes": [
                {"id": "start", "type": "input", "label": "Input", "position": {"x": 100, "y": 250}},
                {"id": "classifier", "type": "agent", "label": "Classifier",
                 "agent_config": {"role": "classifier", "tools": [], "system_prompt": "Classify the following request. Respond with exactly one word: URGENT or NORMAL."},
                 "position": {"x": 350, "y": 250}},
                {"id": "urgent", "type": "agent", "label": "Urgent Handler",
                 "agent_config": {"role": "urgent_handler", "tools": [], "system_prompt": "You handle urgent requests. Respond quickly and directly with high priority."},
                 "position": {"x": 600, "y": 100}},
                {"id": "normal", "type": "agent", "label": "Normal Handler",
                 "agent_config": {"role": "normal_handler", "tools": [], "system_prompt": "You handle standard requests. Respond thoroughly and helpfully."},
                 "position": {"x": 600, "y": 400}},
                {"id": "end", "type": "output", "label": "Output", "position": {"x": 850, "y": 250}},
            ],
            "edges": [
                {"id": "e1", "source": "start", "target": "classifier"},
                {"id": "e2", "source": "classifier", "target": "urgent", "condition": "contains:URGENT"},
                {"id": "e3", "source": "classifier", "target": "normal", "condition": "contains:NORMAL"},
                {"id": "e4", "source": "urgent", "target": "end"},
                {"id": "e5", "source": "normal", "target": "end"},
            ],
        },
    },
]

@router.get("")
async def list_templates():
    return TEMPLATES

@router.get("/{template_id}")
async def get_template(template_id: str):
    t = next((t for t in TEMPLATES if t["id"] == template_id), None)
    if not t:
        from fastapi import HTTPException
        raise HTTPException(404, "Template not found")
    return t