from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from saturu.pages.home import templates

router = APIRouter()


@router.get("/docs", response_class=HTMLResponse)
def docs(request: Request):
    return templates.TemplateResponse(request=request, name="docs.html")
