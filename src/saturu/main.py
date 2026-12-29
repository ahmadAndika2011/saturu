from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

#? Pages
from saturu.pages.home import router as home_router
from saturu.pages.chat import router as chat_router
app.include_router(home_router)
app.include_router(chat_router)

#? API
from saturu.api.api import router as api_router
app.include_router(api_router)
