from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from saturu import tutor

router = APIRouter()


class Answer(BaseModel):
    id: str
    answer: str = Field(min_length=1, max_length=100)


@router.post("/api/check")
def check(body: Answer):
    if body.id not in tutor.sessions:
        raise HTTPException(404, "Ask the question again")
    return tutor.check(body.id, body.answer.strip())
