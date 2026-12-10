from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.routers import events, system, diagnostics
from app.config import EDGE_LOG_DIR

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    EDGE_LOG_DIR.mkdir(parents=True, exist_ok=True)
    yield

app = FastAPI(title="Secure Edge Log Watcher", version="1.0.0", lifespan=lifespan)
app.include_router(events.router)
app.include_router(system.router)
app.include_router(diagnostics.router)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
