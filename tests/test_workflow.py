from datetime import date

from src.legal_intake import MatterIntake, process_matter, should_follow_up


def test_deadline_follow_up_is_sent_with_signed_delivery() -> None:
    calls = []

    def fake_send(to: str, subject: str, body: str):
        calls.append((to, subject, body))
        return {"data": {"message_id": f"msg-{len(calls)}"}}

    matter = MatterIntake("M-17", "client@example.com", "https://documents.example/signed/M-17", date(2026, 10, 28))
    result = process_matter(matter, date(2026, 10, 25), fake_send)

    assert result == {"matter_id": "M-17", "message_id": "msg-1", "follow_up_sent": True}
    assert len(calls) == 2
    assert "Deadline follow-up" in calls[1][1]
    assert should_follow_up(date(2026, 11, 20), date(2026, 10, 25)) is False
