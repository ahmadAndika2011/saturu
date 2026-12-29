from fastapi import APIRouter

router = APIRouter()

#? Pages
from saturu.pages.home import router as home_router
from saturu.pages.chat import router as chat_router
router.include_router(home_router)
router.include_router(chat_router)
from saturu.pages.docs import router as docs_router
router.include_router(docs_router)

#? API
from saturu.api.routes.ask import router as ask_router
router.include_router(ask_router)
from saturu.api.routes.check import router as check_router
router.include_router(check_router)
