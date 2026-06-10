def send_email(to: str, subject: str, content: str) -> dict:
    return {"channel": "email", "to": to, "subject": subject, "status": "mock_sent"}


def send_dingtalk(user_id: str, content: str) -> dict:
    return {"channel": "dingtalk", "user_id": user_id, "status": "mock_sent"}
