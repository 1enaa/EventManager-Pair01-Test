import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from .database import Base, engine
from .routers import events, participants, registrations


app = FastAPI(
    title="Event Manager API",
    description="A teaching project for Git, Docker and CI/CD",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    Base.metadata.create_all(bind=engine)
except Exception:
    pass  # another replica created the tables first

app.include_router(events.router)
app.include_router(participants.router)
app.include_router(registrations.router)

# Prometheus metrics: must come AFTER the routers are included,
# so should_ignore_untemplated and route templates see all routes
Instrumentator(
    should_group_status_codes=False,   # keep exact codes (500), needed for status=~'5..'
    should_ignore_untemplated=True,
).instrument(app).expose(app, endpoint="/metrics")


@app.get("/")
def root():
    return {
        "message": "Welcome to Event Manager API"
    }


# Lab 9 load test: fails on demand, only when explicitly enabled
if os.getenv("ENABLE_FAULT_INJECTION") == "true":
    @app.get("/debug/error")
    def debug_error():
        raise RuntimeError("Injected error for Lab 9 load test")
if os.getenv("ENABLE_FAULT_INJECTION") == "true":
    @app.get("/debug/error")
    def debug_error():
        raise RuntimeError("Injected error for Lab 9 load test")