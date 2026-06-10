from app.schemas.task_book import TaskBookParseResponse
from app.services.llm_service import llm_service


def parse_task_book(file_path: str) -> dict:
    items = llm_service.extract_task_items(content=f"file:{file_path}")
    return {
        "source": file_path,
        "items": items,
        "summary": "已完成 mock 任务书解析，后续可接入 Word/PDF/Excel 解析。",
    }


def parse_task_book_text(content: str) -> TaskBookParseResponse:
    items = llm_service.extract_task_items(content)
    return TaskBookParseResponse(
        items=items,
        summary="已从文本中 mock 提取结构化目标指标。",
    )
