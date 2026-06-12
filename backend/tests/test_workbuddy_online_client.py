from app.services.workbuddy_online_client import _extract_json_from_text, _payload_to_text


def test_extract_json_from_fenced_block():
    text = '解析完成\n```json\n{"basic_info": {"employee_id": "1"}, "tasks": {}}\n```'
    payload = _extract_json_from_text(text)
    assert payload is not None
    assert payload["basic_info"]["employee_id"] == "1"


def test_extract_json_from_plain_object():
    text = '结果如下：{"basic_info": {"teacher_name": "张三"}, "tasks": {"teaching": []}}'
    payload = _extract_json_from_text(text)
    assert payload is not None
    assert payload["basic_info"]["teacher_name"] == "张三"


def test_payload_to_text_collects_nested_fields():
    payloads = [
        {"type": "message", "content": "正在解析"},
        {"data": {"text": "完成"}},
    ]
    assert _payload_to_text(payloads) == "正在解析完成"
