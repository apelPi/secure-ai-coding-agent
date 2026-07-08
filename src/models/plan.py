from pydantic import BaseModel


class Plan(BaseModel):
    approach: str
    steps: list[str]