from pydantic import BaseModel


class Code(BaseModel):
    source: str
    language: str = "python"