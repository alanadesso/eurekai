import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from eurekai.api.routes import router
from eurekai.db import Base, SessionLocal, engine
from eurekai.models import ResearchRun
from eurekai.seeding import auto_seed_if_empty

logging.basicConfig(level=logging.INFO)


def _fail_interrupted_runs() -> None:
    # In-process pipeline tasks don't survive restarts.
    with SessionLocal() as session:
        stuck = (
            session.query(ResearchRun)
            .filter(ResearchRun.status.in_(("pending", "clarifying",
                                            "researching", "synthesizing")))
            .all()
        )
        for run in stuck:
            run.status = "failed"
            run.error = "interrupted by backend restart"
            run.completed_at = datetime.now(timezone.utc)
        session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    _fail_interrupted_runs()
    auto_seed_if_empty()
    yield


app = FastAPI(title="eurekai", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://eurekai.localhost", "http://localhost:3050"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
