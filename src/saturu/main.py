from fastapi import FastAPI

app = FastAPI()

#? Pages
from saturu.pages.home import router as home_router
app.include_router(home_router)