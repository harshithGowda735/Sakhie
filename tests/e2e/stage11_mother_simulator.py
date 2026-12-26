"""Reusable HTTP Mother/Son Simulator for Stage 11 E2E testing against live Sakhie backend.

Never bypasses authentication, never prints tokens/passwords/API keys.
"""

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class TestAccount:
    name: str
    email: str
    role: str
    user_id: str
    token: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


class SakhieLiveClient:
    def __init__(self, base_url: str = "http://localhost:8000", timeout: float = 45.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def health(self) -> dict[str, Any]:
        r = self._client.get("/health")
        r.raise_for_status()
        return r.json()

    def register(
        self, *, name: str, email: str, password: str, role: str, lang: str = "en-IN"
    ) -> TestAccount:
        r = self._client.post(
            "/api/v1/auth/register",
            json={
                "name": name,
                "email": email,
                "password": password,
                "role": role,
                "preferred_language": lang,
            },
        )
        r.raise_for_status()
        body = r.json()
        return TestAccount(
            name=name,
            email=email,
            role=role,
            user_id=body["user"]["id"],
            token=body["access_token"],
        )

    def pair_family(self, son: TestAccount, mother: TestAccount) -> str:
        inv = self._client.post(
            "/api/v1/pairing/invitations", headers=son.headers, json={}
        )
        inv.raise_for_status()
        qr_payload = inv.json()["qr_payload"]
        acc = self._client.post(
            "/api/v1/pairing/invitations/respond",
            headers=mother.headers,
            json={"token_or_payload": qr_payload, "decision": "accept"},
        )
        acc.raise_for_status()
        return acc.json()["relationship_id"]

    def post(self, path: str, account: TestAccount, json_body: dict[str, Any] | None = None) -> httpx.Response:
        return self._client.post(path, headers=account.headers, json=json_body)

    def get(self, path: str, account: TestAccount) -> httpx.Response:
        return self._client.get(path, headers=account.headers)

    def patch(self, path: str, account: TestAccount, json_body: dict[str, Any]) -> httpx.Response:
        return self._client.patch(path, headers=account.headers, json=json_body)

    def delete(self, path: str, account: TestAccount) -> httpx.Response:
        return self._client.delete(path, headers=account.headers)

    def send_audio_turn(
        self,
        account: TestAccount,
        wav_bytes: bytes,
        language_code: str,
        session_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> httpx.Response:
        data: dict[str, str] = {"language_code": language_code}
        if session_id:
            data["session_id"] = session_id
        if idempotency_key:
            data["idempotency_key"] = idempotency_key
        return self._client.post(
            "/api/v1/voice/audio-turn",
            headers=account.headers,
            files={"audio": ("sim.wav", wav_bytes, "audio/wav")},
            data=data,
        )
