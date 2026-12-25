"""Shared asynchronous HTTP client for Sarvam AI APIs."""

import asyncio
from typing import Any

import httpx
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger("sakhie.sarvam.http")

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class SarvamHttpClient:
    """Thin async HTTP wrapper with timeouts, bounded retries, and error mapping.

    Never logs API keys, audio bytes, or user conversation content.
    """

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        backoff_base_seconds: float = 0.25,
    ) -> None:
        self._settings = settings
        self._owns_client = client is None
        self._backoff_base = backoff_base_seconds

        if client is None:
            timeout = httpx.Timeout(
                timeout=settings.sarvam_timeout_seconds,
                connect=settings.sarvam_connect_timeout_seconds,
            )
            self._client = httpx.AsyncClient(
                base_url=settings.sarvam_base_url,
                timeout=timeout,
            )
        else:
            self._client = client

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def _auth_headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        api_key = self._settings.sarvam_api_key.strip()
        if not api_key:
            raise AppError(
                code="sarvam_missing_api_key",
                message="SARVAM_API_KEY is not configured.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        headers = {"api-subscription-key": api_key}
        if extra:
            headers.update(extra)
        return headers

    async def post_json(
        self,
        path: str,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
        stage: str = "sarvam",
    ) -> dict[str, Any]:
        return await self._request_with_retry(
            method="POST",
            path=path,
            stage=stage,
            json=payload,
            headers=self._auth_headers(extra_headers),
        )

    async def post_multipart(
        self,
        path: str,
        files: dict[str, Any],
        data: dict[str, str],
        stage: str = "sarvam_stt",
    ) -> dict[str, Any]:
        return await self._request_with_retry(
            method="POST",
            path=path,
            stage=stage,
            files=files,
            data=data,
            headers=self._auth_headers(),
        )

    async def _request_with_retry(
        self,
        method: str,
        path: str,
        stage: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        max_attempts = max(1, self._settings.sarvam_max_retries + 1)

        for attempt in range(1, max_attempts + 1):
            try:
                response = await self._client.request(method, path, **kwargs)
            except httpx.TimeoutException as exc:
                logger.warning(
                    "Sarvam %s timeout (attempt %d/%d)", stage, attempt, max_attempts
                )
                if attempt < max_attempts:
                    await asyncio.sleep(self._backoff_base * (2 ** (attempt - 1)))
                    continue
                raise AppError(
                    code="sarvam_timeout",
                    message=f"Sarvam {stage} request timed out.",
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                ) from exc
            except httpx.RequestError as exc:
                logger.warning(
                    "Sarvam %s network error (attempt %d/%d)",
                    stage,
                    attempt,
                    max_attempts,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(self._backoff_base * (2 ** (attempt - 1)))
                    continue
                raise AppError(
                    code="sarvam_network_error",
                    message=f"Unable to reach Sarvam {stage} service.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                ) from exc

            if response.status_code in RETRYABLE_STATUS_CODES:
                logger.warning(
                    "Sarvam %s returned HTTP %d (attempt %d/%d)",
                    stage,
                    response.status_code,
                    attempt,
                    max_attempts,
                )
                if attempt < max_attempts:
                    await asyncio.sleep(self._backoff_base * (2 ** (attempt - 1)))
                    continue
                if response.status_code == 429:
                    raise AppError(
                        code="sarvam_rate_limited",
                        message=f"Sarvam {stage} rate limit exceeded.",
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    )
                raise AppError(
                    code="sarvam_provider_error",
                    message=f"Sarvam {stage} returned HTTP {response.status_code}.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )

            if response.status_code in (401, 403):
                logger.error("Sarvam %s authentication failed (HTTP %d)", stage, response.status_code)
                raise AppError(
                    code="sarvam_auth_error",
                    message="Sarvam API authentication failed. Verify SARVAM_API_KEY.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )

            if response.status_code >= 400:
                logger.warning("Sarvam %s rejected request (HTTP %d)", stage, response.status_code)
                raise AppError(
                    code="sarvam_bad_request",
                    message=f"Sarvam {stage} rejected the request (HTTP {response.status_code}).",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )

            try:
                body = response.json()
            except ValueError as exc:
                raise AppError(
                    code="sarvam_invalid_response",
                    message=f"Sarvam {stage} returned non-JSON response.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                ) from exc

            if not isinstance(body, dict):
                raise AppError(
                    code="sarvam_invalid_response",
                    message=f"Sarvam {stage} returned an unexpected JSON structure.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )
            return body

        raise AppError(
            code="sarvam_provider_error",
            message=f"Sarvam {stage} failed after retries.",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
