class LLMService:
    """Mock LLM adapter. Replace this with a real provider integration later."""

    def extract_task_items(self, content: str) -> list[dict]:
        return [
            {
                "category": "teaching",
                "name": "本科教学工作量",
                "target_value": 120,
                "unit": "课时",
                "risk_hint": "关注学期末课时缺口",
            },
            {
                "category": "research",
                "name": "高水平论文",
                "target_value": 2,
                "unit": "篇",
                "risk_hint": "论文产出周期较长，建议提前跟进",
            },
        ]

    def generate_text(self, prompt: str) -> str:
        return "当前为 mock 提醒文本：请关注年度目标完成进度，并及时补充业绩材料。"


llm_service = LLMService()
