"""Small field-service workflow: secure an audio object and act on its transcript."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import requests
from openai import OpenAI

BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        self.error = error
        self.status = status
        super().__init__(str(error))


def _envelope(response: requests.Response) -> dict[str, Any]:
    payload = response.json()
    if not payload.get("ok"):
        raise InfraiError(payload.get("error", "request rejected"), response.status_code)
    return payload


def _post(path: str, key: str, body: dict[str, Any]) -> dict[str, Any]:
    for attempt in range(3):
        response = requests.request(
            method="POST",
            url=f"{BASE_URL}{path}",
            headers={"Authorization": f"Bearer {key}"},
            json=body,
            timeout=30,
        )
        if response.status_code == 429 and attempt < 2:
            retry_after = response.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else 2**attempt
            time.sleep(delay)
            continue
        return _envelope(response)
    raise RuntimeError("request retry budget exhausted")


def ensure_bucket(bucket: str, key: str) -> None:
    _post("/storage/bucket/create", key, {"name": bucket})


def audio_download_url(bucket: str, object_key: str, key: str) -> str:
    result = _post(
        f"/storage/object/presign/{bucket}/{object_key}",
        key,
        {"op": "get", "expires_seconds": 900, "response_disposition": "inline"},
    )
    return result["data"]["url"]


@dataclass(frozen=True)
class WorkOrderRequest:
    work_order_id: str
    technician_id: str
    transcript: str
    audio_key: str


@dataclass(frozen=True)
class DispatchDecision:
    work_order_id: str
    status: str
    follow_up: str
    technician_id: str
    audio_url: str


def decide_follow_up(transcript: str) -> tuple[str, str]:
    text = transcript.lower()
    if any(word in text for word in ("unsafe", "leak", "sparking", "injured")):
        return "escalate", "Dispatch supervisor and block remote closeout."
    if any(word in text for word in ("fixed", "repaired", "resolved")):
        return "ready_to_close", "Request a customer confirmation photo."
    return "needs_review", "Ask the technician for a diagnosis and next visit time."


def act_on_transcript(request: WorkOrderRequest, api_key: str, bucket: str) -> DispatchDecision:
    ensure_bucket(bucket, api_key)
    audio_url = audio_download_url(bucket, request.audio_key, api_key)
    status, follow_up = decide_follow_up(request.transcript)
    return DispatchDecision(request.work_order_id, status, follow_up, request.technician_id, audio_url)


def summarize_with_infrai(transcript: str) -> str:
    client = OpenAI(base_url="https://api.infrai.cc/v1", api_key=os.environ["INFRAI_API_KEY"])
    response = client.chat.completions.create(
        model="auto",
        messages=[
            {"role": "system", "content": "Summarize a field-service transcript in one terse sentence."},
            {"role": "user", "content": transcript},
        ],
    )
    return response.choices[0].message.content or ""


if __name__ == "__main__":
    api_key = os.environ["INFRAI_API_KEY"]
    example = WorkOrderRequest("WO-1042", "tech-7", "The pump is repaired and running.", "WO-1042.m4a")
    print(act_on_transcript(example, api_key, os.environ.get("INFRAI_BUCKET", "field-audio")))

