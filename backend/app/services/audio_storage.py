"""Storage abstraction for private genuine family voice recordings."""

import os
import tempfile
from pathlib import Path
from typing import Protocol

from fastapi import status

from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger("sakhie.audio.storage")


class AudioStorage(Protocol):
    """Abstract interface allowing local storage now and object storage later."""

    def put(self, storage_key: str, data: bytes) -> None: ...
    def get(self, storage_key: str) -> bytes: ...
    def exists(self, storage_key: str) -> bool: ...
    def delete(self, storage_key: str) -> None: ...


class LocalAudioStorage:
    """Development local filesystem implementation compatible with Docker volumes.

    Stores files outside publicly served directories, prevents path traversal,
    writes atomically via temp files, and never leaks raw filesystem paths.
    """

    def __init__(self, root_dir: str | Path) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, storage_key: str) -> Path:
        if (
            not storage_key
            or "\x00" in storage_key
            or "\\" in storage_key
            or storage_key.startswith("/")
            or ".." in Path(storage_key).parts
        ):
            raise AppError(
                code="invalid_storage_key",
                message="Invalid audio storage key.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        resolved = (self._root / storage_key).resolve()
        try:
            resolved.relative_to(self._root)
        except ValueError as exc:
            raise AppError(
                code="invalid_storage_key",
                message="Invalid audio storage key.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc
        return resolved

    def put(self, storage_key: str, data: bytes) -> None:
        target = self._safe_path(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: str | None = None
        try:
            fd, tmp_path = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_")
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp_path, target)
            tmp_path = None
        except OSError as exc:
            logger.error("Failed to store audio object (key=%s)", storage_key)
            raise AppError(
                code="audio_storage_error",
                message="Unable to store voice message audio.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def get(self, storage_key: str) -> bytes:
        target = self._safe_path(storage_key)
        if not target.is_file():
            raise AppError(
                code="audio_storage_missing",
                message="Voice message audio is not available.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        try:
            return target.read_bytes()
        except OSError as exc:
            logger.error("Failed to read audio object (key=%s)", storage_key)
            raise AppError(
                code="audio_storage_error",
                message="Unable to read voice message audio.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

    def exists(self, storage_key: str) -> bool:
        target = self._safe_path(storage_key)
        return target.is_file()

    def delete(self, storage_key: str) -> None:
        target = self._safe_path(storage_key)
        if target.is_file():
            try:
                target.unlink()
            except OSError:
                logger.warning("Failed to remove audio object (key=%s)", storage_key)
