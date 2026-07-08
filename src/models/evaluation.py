from pydantic import BaseModel


class Evaluation(BaseModel):
    success: bool
    reasoning: str
    suggestions: str | None = None