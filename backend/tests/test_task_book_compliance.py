"""Tests for task book compliance validation via parse-task-book skill."""

import importlib.util
from pathlib import Path

SKILL_SCRIPT = Path(r"C:\Users\Lenovo\.workbuddy\skills\parse-task-book\scripts\parse_task_book.py")


def _load_skill():
    spec = importlib.util.spec_from_file_location("parse_task_book", SKILL_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _sample_text(
    *,
    assess_end_year: str = "2027",
    with_rsc: bool = False,
    sign_year: str = "2024",
) -> str:
    rsc = "RSCSZK 批注内容" if with_rsc else ""
    return f"""
中山大学 [软件工程学院] 岗位职责、目标任务书
甲方：中山大学
乙方（具体二级单位）：软件工程学院
丙方：测试888
受聘职务或岗位：讲师
职工号：8888888888888
考核时间：自 {sign_year} 年 5 月 6 日起至 {assess_end_year} 年 5 月 5 日止
1．教学任务
{rsc}
甲方（盖章）
法定代表人（或委托代理人）：李四
{sign_year} 年 5 月 6 日
乙方（盖章）
负责人：王五
{sign_year} 年 5 月 6 日
丙方（签字）
{sign_year} 年 5 月 6 日
"""


def test_three_year_period_passes():
    skill = _load_skill()
    text = _sample_text(assess_end_year="2027")
    info = skill.extract_basic_info(text)
    errors = skill.validate_task_book_compliance(
        text,
        info,
        {"employee_id": "8888888888888", "teacher_name": "测试888", "position": "讲师"},
    )
    assert errors == []


def test_six_year_period_fails():
    skill = _load_skill()
    text = _sample_text(assess_end_year="2030")
    info = skill.extract_basic_info(text)
    errors = skill.validate_task_book_compliance(text, info)
    assert any("三年" in err for err in errors)


def test_annotation_marker_fails():
    skill = _load_skill()
    text = _sample_text(with_rsc=True)
    info = skill.extract_basic_info(text)
    errors = skill.validate_task_book_compliance(text, info)
    assert any("批注" in err for err in errors)


def test_sign_date_mismatch_fails():
    skill = _load_skill()
    text = _sample_text()
    text = text.replace("丙方（签字）\n2024 年 5 月 6 日", "丙方（签字）\n2025 年 1 月 1 日")
    info = skill.extract_basic_info(text)
    errors = skill.validate_task_book_compliance(text, info)
    assert any("一致" in err for err in errors)


def test_pipe_table_signature_dates():
    skill = _load_skill()
    text = """
考核时间：自 2024 年 5 月 6 日起至 2027 年 5 月 5 日止
甲方（盖章） | 乙方（盖章） | 丙方（签字）
法定代表人（或委托代理人）：李四 | 负责人：王五 |
2024 年 5 月 6 日 | 2024 年 5 月 6 日 | 2024 年 5 月 6 日
"""
    dates = skill.extract_signing_dates(text)
    assert dates["sign_date_party_a"] == "2024年5月6日"
    assert dates["sign_date_party_b"] == "2024年5月6日"
    assert dates["sign_date_party_c"] == "2024年5月6日"


def test_tab_column_signature_dates():
    """模拟 Word 三列制表符横排签字页（与用户截图一致）。"""
    skill = _load_skill()
    text = """
考核时间：自 2024 年 5 月 6 日起至 2027 年 5 月 5 日止
甲方（盖章）：\t乙方（盖章）：\t丙方（签字）：
法定代表人（或委托代理人）：\t负责人：\t
2024 年 5 月 6 日\t2024 年 5 月 6 日\t2024 年 5 月 6 日
"""
    dates = skill.extract_signing_dates(text)
    assert dates["sign_date_party_a"] == "2024年5月6日"
    assert dates["sign_date_party_b"] == "2024年5月6日"
    assert dates["sign_date_party_c"] == "2024年5月6日"

    info = skill.extract_basic_info(text)
    errors = skill.validate_task_book_compliance(text, info)
    assert not any("甲方" in err and "日期" in err for err in errors)
    assert not any("乙方" in err and "日期" in err for err in errors)


def test_space_column_signature_dates():
    """三列日期仅用单个空格分隔（Word 表格常见）。"""
    skill = _load_skill()
    text = """
考核时间：自 2024 年 5 月 6 日起至 2027 年 5 月 5 日止
甲方（盖章）：  乙方（盖章）：  丙方（签字）：
法定代表人（或委托代理人）：  负责人：
2024 年 5 月 6 日 2024 年 5 月 6 日 2024 年 5 月 6 日
"""
    dates = skill.extract_signing_dates(text)
    assert dates["sign_date_party_a"] == "2024年5月6日"
    assert dates["sign_date_party_b"] == "2024年5月6日"
    assert dates["sign_date_party_c"] == "2024年5月6日"


def test_vertical_signature_dates_fallback():
    """竖排三列（每列标签+日期分行）兜底提取。"""
    skill = _load_skill()
    text = """
考核时间：自 2024 年 5 月 6 日起至 2027 年 5 月 5 日止
甲方（盖章）：
法定代表人（或委托代理人）：
2024 年 5 月 6 日
乙方（盖章）：
负责人：
2024 年 5 月 6 日
丙方（签字）：
2024 年 5 月 6 日
"""
    dates = skill.extract_signing_dates(text)
    assert dates["sign_date_party_a"] == "2024年5月6日"
    assert dates["sign_date_party_b"] == "2024年5月6日"
    assert dates["sign_date_party_c"] == "2024年5月6日"


def test_pdf_party_column_assignment():
    skill = _load_skill()
    bounds = {"a": (0.0, 200.0), "b": (200.0, 400.0), "c": (400.0, 600.0)}
    assert skill._party_for_pdf_x(100.0, bounds) == "a"
    assert skill._party_for_pdf_x(300.0, bounds) == "b"
    assert skill._party_for_pdf_x(500.0, bounds) == "c"


def test_detect_party_visuals_missing_file():
    skill = _load_skill()
    result = skill._detect_party_visuals("/nonexistent/file.pdf", "")
    assert result["detection_mode"] == "none"
    assert result["party_a_sealed"] is None


def test_research_pdf_linebreak_item_four():
    """PDF 换行导致第④条科研项目被拆行时，应合并为一条且目标为 1 项。"""
    skill = _load_skill()
    section = """
（2）科研项目完成以下所有任务目标：
①主持 1 项国家级科研项目；
②主持 1 项省部级纵向科研项目；
③主持横向科研项目（含地方政府项目、成果转换项目）总和 60 万以上；
④作为参与单位负责人或项目主要参与者（前三名，排名含项目主持人）参加/在
研 1 项下列科研项目：经科研管理部门认定的国家级或省部级重大或重点科研项目；
单项到账金额300 万以上的横向科研项目（含地方政府项目、成果转化项目） 。
3
"""
    indicators = skill.extract_research(section)
    projects = [x for x in indicators if x.get("sub_category") != "论文发表"]
    assert len(projects) == 4
    last = projects[-1]
    assert last["sub_category"] == "参与科研项目"
    assert "参加在研 1 项" in last["requirement"]
    assert last["target_value"] == "1 项"
    assert "3" not in last["requirement"].split()[-1:]
