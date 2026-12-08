
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import get_settings
from app.services import llm
from app.services.store import get_store
from app.services.auto_ingest import ingest_knowledge_base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize persistent document storage
    get_store()

    # Automatically index PDFs from knowledge_base
    ingest_knowledge_base()

    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="GraphRAG Knowledge Graph Chatbot",
        version="1.0.0",
        description="Hybrid graph + retrieval chatbot powered by Ollama (and optional Neo4j).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router, prefix="/api")

    # Serve frontend if present
    frontend = Path(__file__).resolve().parents[2] / "frontend"

    if frontend.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=str(frontend), html=True),
            name="frontend",
        )

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    s = get_settings()

    uvicorn.run(
        "app.main:app",
        host=s.app_host,
        port=s.app_port,
        reload=True,
    )
