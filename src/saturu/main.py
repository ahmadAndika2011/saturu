from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from saturu.api.api import router

app = FastAPI(docs_url=None, redoc_url=None)  # /docs is our own page
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(router)
