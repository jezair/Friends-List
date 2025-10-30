import uuid
from pydantic import BaseModel, ConfigDict
from typing import Optional

class FriendBase(BaseModel):
    name: str
    profession: str
    profession_description: Optional[str] = None


class FriendRead(FriendBase):
    id: uuid.UUID
    photo_url: str

    model_config = ConfigDict(from_attributes=True)

class QuestionRequest(BaseModel):
    question: str

class AnswerResponse(BaseModel):
    answer: str