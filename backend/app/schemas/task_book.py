from pydantic import BaseModel


class TaskBookParseRequest(BaseModel):
    content: str


class ParsedTaskItem(BaseModel):
    category: str
    name: str
    target_value: float
    unit: str
    risk_hint: str | None = None


class TaskBookParseResponse(BaseModel):
    items: list[ParsedTaskItem]
    summary: str
