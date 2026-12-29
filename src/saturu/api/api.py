from fastapi import APIRouter
from pydantic import BaseModel, Field

from saturu.get_answer import full_answer

router = APIRouter(prefix="/api")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=250)


@router.post("/ask")
def ask(body: Question):
    topic, answer = full_answer(body.question.strip())
    return {"topic": topic, "answer": answer}
