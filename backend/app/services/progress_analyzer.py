from app.schemas.progress import ProgressItem, TeacherProgress


def calculate_progress_item(category: str, target_value: float, achieved_value: float) -> ProgressItem:
    completion_rate = achieved_value / target_value if target_value else 0
    gap = max(target_value - achieved_value, 0)

    if completion_rate >= 0.9:
        risk_level = "low"
    elif completion_rate >= 0.6:
        risk_level = "medium"
    else:
        risk_level = "high"

    return ProgressItem(
        category=category,
        target_value=target_value,
        achieved_value=achieved_value,
        completion_rate=round(completion_rate, 4),
        gap=gap,
        risk_level=risk_level,
    )


def analyze_teacher_progress(teacher_id: int) -> TeacherProgress:
    items = [
        calculate_progress_item("teaching", target_value=120, achieved_value=80),
        calculate_progress_item("research", target_value=2, achieved_value=1),
    ]
    overall_completion_rate = sum(item.completion_rate for item in items) / len(items)
    risk_level = "high" if any(item.risk_level == "high" for item in items) else "medium"

    return TeacherProgress(
        teacher_id=teacher_id,
        overall_completion_rate=round(overall_completion_rate, 4),
        risk_level=risk_level,
        items=items,
    )
