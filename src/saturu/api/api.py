from fastapi import APIRouter
from pydantic import BaseModel, Field

from saturu.get_answer import full_answer

router = APIRouter()

#? Pages
from saturu.pages.home import router as home_router
from saturu.pages.chat import router as chat_router
router.include_router(home_router)
router.include_router(chat_router)


#? API
class Question(BaseModel):
    question: str = Field(min_length=1, max_length=250)


@router.post("/api/ask")
def ask(body: Question):
    topic, answer = full_answer(body.question.strip())
    return {"topic": topic, "answer": answer}
