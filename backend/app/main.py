from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db.database import init_db
from app.channels.manager import start_all, stop_all
from app.api import agents, workflows, monitoring, templates

app = FastAPI(title="Agent Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(workflows.router)
app.include_router(monitoring.router)
app.include_router(templates.router)

@app.on_event("startup")
async def startup():
    await init_db()
    await start_all()

@app.on_event("shutdown")
async def shutdown():
    await stop_all()

@app.get("/health")
async def health():
    return {"status": "ok"}