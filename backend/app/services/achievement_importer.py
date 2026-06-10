def import_achievements(file_path: str) -> dict:
    return {
        "source": file_path,
        "total_rows": 3,
        "imported_rows": 3,
        "skipped_rows": 0,
        "warnings": [],
        "items": [
            {"category": "teaching", "name": "本科教学工作量", "value": 80, "unit": "课时"},
            {"category": "research", "name": "高水平论文", "value": 1, "unit": "篇"},
        ],
    }
