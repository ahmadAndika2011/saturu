from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from saturu import tutor
from saturu.get_answer import full_answer

router = APIRouter()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=250)


@router.post("/api/ask")
def ask(body: Question):
    """Solve the question, but return only the first technique."""
    topic, explanation = full_answer(body.question.strip())
    first = tutor.start(topic, explanation)
    if first is None:
        raise HTTPException(422, "Could not solve this question")
    return first
