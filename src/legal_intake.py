"""Small legal intake service using one Infrai account key."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import date
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc/v1"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                query: dict[str, str] | None = None) -> dict[str, Any]:
        url = self.base_url + path
        if query:
            url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
        body = json.dumps(payload).encode() if payload is not None else None
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(3):
            try:
                response = urlopen(Request(url, data=body, headers=headers, method=method), timeout=20)
                status = response.status
                envelope = json.loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read().decode())
            except (URLError, TimeoutError) as exc:
                if attempt == 2:
                    raise RuntimeError("Infrai transport failed") from exc
                time.sleep(2 ** attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                if status == 429 and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise RuntimeError("request did not complete")

    def configure_autorecharge(self, trigger_balance: float, recharge_amount: float) -> dict[str, Any]:
        # Canonical account capability: infrai.account.autorecharge.configure
        return self.request("PUT", "/v1/account/autorecharge/configure", {
            "trigger_balance": trigger_balance,
            "recharge_amount": recharge_amount,
        })

    def send_email(self, recipient: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/v1/email/send", {
            "to": recipient,
            "subject": subject,
            "body": body,
        })


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    recipient: str
    signed_document_url: str
    deadline: date


def should_follow_up(deadline: date, today: date, lead_days: int = 3) -> bool:
    """Return true when a matter needs a deadline reminder."""
    days_left = (deadline - today).days
    return 0 <= days_left <= lead_days


def process_matter(
    matter: MatterIntake,
    today: date,
    send: Callable[[str, str, str], dict[str, Any]],
) -> dict[str, Any]:
    """Deliver the signed document and send a reminder when its deadline is close."""
    delivery = send(
        matter.recipient,
        f"Signed documents for matter {matter.matter_id}",
        f"Review the signed document: {matter.signed_document_url}",
    )
    follow_up = should_follow_up(matter.deadline, today)
    if follow_up:
        send(
            matter.recipient,
            f"Deadline follow-up for matter {matter.matter_id}",
            f"The matter deadline is {matter.deadline.isoformat()}.",
        )
    return {
        "matter_id": matter.matter_id,
        "message_id": delivery["data"]["message_id"],
        "follow_up_sent": follow_up,
    }


def main() -> None:
    """Run the cutover-facing example with an environment key."""
    client = InfraiClient()
    client.configure_autorecharge(trigger_balance=5, recharge_amount=25)
    matter = MatterIntake(
        matter_id=os.environ.get("MATTER_ID", "matter-demo"),
        recipient=os.environ["MATTER_RECIPIENT"],
        signed_document_url=os.environ["SIGNED_DOCUMENT_URL"],
        deadline=date.fromisoformat(os.environ["MATTER_DEADLINE"]),
    )
    result = process_matter(matter, date.today(), client.send_email)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
