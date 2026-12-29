from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from saturu.pages.home import templates

router = APIRouter()


@router.get("/chat", response_class=HTMLResponse)
def chat(request: Request):
    return templates.TemplateResponse(request=request, name="chat.html")
