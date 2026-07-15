from __future__ import annotations

import io
import logging
import mimetypes
import os
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class FileStorage(ABC):
    @abstractmethod
    async def upload(self, file_path: str, data: bytes, content_type: Optional[str] = None) -> str:
        ...

    @abstractmethod
    async def download(self, file_path: str) -> Optional[bytes]:
        ...

    @abstractmethod
    async def delete(self, file_path: str) -> bool:
        ...

    @abstractmethod
    def get_url(self, file_path: str) -> str:
        ...

    @abstractmethod
    async def list_files(self, prefix: str = "") -> list[str]:
        ...

    def generate_path(self, directory: str, filename: str) -> str:
        ext = Path(filename).suffix
        unique = f"{uuid.uuid4().hex}{ext}"
        return f"{directory}/{unique}"


class LocalFileStorage(FileStorage):
    def __init__(self) -> None:
        self._base_path = Path(settings.STORAGE_LOCAL_PATH)
        self._base_path.mkdir(parents=True, exist_ok=True)

    def _resolve(self, file_path: str) -> Path:
        full = self._base_path / file_path
        full = full.resolve()
        if not str(full).startswith(str(self._base_path.resolve())):
            raise PermissionError(f"Path traversal detected: {file_path}")
        full.parent.mkdir(parents=True, exist_ok=True)
        return full

    async def upload(self, file_path: str, data: bytes, content_type: Optional[str] = None) -> str:
        target = self._resolve(file_path)
        target.write_bytes(data)
        logger.debug("File uploaded locally: %s (%d bytes)", file_path, len(data))
        return str(target)

    async def download(self, file_path: str) -> Optional[bytes]:
        target = self._resolve(file_path)
        if not target.exists():
            return None
        return target.read_bytes()

    async def delete(self, file_path: str) -> bool:
        target = self._resolve(file_path)
        if not target.exists():
            return False
        target.unlink()
        logger.debug("File deleted locally: %s", file_path)
        return True

    def get_url(self, file_path: str) -> str:
        return f"/api/v1/storage/{file_path}"

    async def list_files(self, prefix: str = "") -> list[str]:
        search_path = self._base_path / prefix
        if not search_path.exists():
            return []
        return [
            str(p.relative_to(self._base_path))
            for p in search_path.rglob("*")
            if p.is_file()
        ]


class S3FileStorage(FileStorage):
    def __init__(self) -> None:
        import boto3
        from botocore.config import Config as BotoConfig

        config = BotoConfig(
            retries={"max_attempts": 3, "mode": "adaptive"},
            connect_timeout=10,
            read_timeout=30,
        )
        kwargs = {
            "service_name": "s3",
            "region_name": settings.STORAGE_S3_REGION,
            "config": config,
        }
        if settings.STORAGE_S3_ACCESS_KEY and settings.STORAGE_S3_SECRET_KEY:
            kwargs["aws_access_key_id"] = settings.STORAGE_S3_ACCESS_KEY
            kwargs["aws_secret_access_key"] = settings.STORAGE_S3_SECRET_KEY
        if settings.STORAGE_S3_ENDPOINT:
            kwargs["endpoint_url"] = settings.STORAGE_S3_ENDPOINT

        self._client = boto3.client(**kwargs)
        self._bucket = settings.STORAGE_S3_BUCKET
        logger.info("S3 storage initialized: bucket=%s region=%s", self._bucket, settings.STORAGE_S3_REGION)

    async def upload(self, file_path: str, data: bytes, content_type: Optional[str] = None) -> str:
        if content_type is None:
            content_type, _ = mimetypes.guess_type(file_path)
        kwargs = {
            "Bucket": self._bucket,
            "Key": file_path,
            "Body": data,
        }
        if content_type:
            kwargs["ContentType"] = content_type
        self._client.put_object(**kwargs)
        logger.debug("File uploaded to S3: %s (%d bytes)", file_path, len(data))
        return file_path

    async def download(self, file_path: str) -> Optional[bytes]:
        try:
            resp = self._client.get_object(Bucket=self._bucket, Key=file_path)
            return resp["Body"].read()
        except self._client.exceptions.NoSuchKey:
            return None

    async def delete(self, file_path: str) -> bool:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=file_path)
            logger.debug("File deleted from S3: %s", file_path)
            return True
        except Exception:
            logger.exception("Failed to delete S3 object: %s", file_path)
            return False

    def get_url(self, file_path: str) -> str:
        from boto3.utils import fix_s3_host

        if settings.STORAGE_S3_ENDPOINT:
            return f"{settings.STORAGE_S3_ENDPOINT}/{self._bucket}/{file_path}"
        region = settings.STORAGE_S3_REGION or "us-east-1"
        return f"https://{self._bucket}.s3.{region}.amazonaws.com/{file_path}"

    async def list_files(self, prefix: str = "") -> list[str]:
        keys: list[str] = []
        paginator = self._client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self._bucket, Prefix=prefix)
        for page in pages:
            for obj in page.get("Contents", []):
                keys.append(obj["Key"])
        return keys


def get_storage_backend() -> FileStorage:
    backend = settings.STORAGE_BACKEND.lower()
    if backend == "s3":
        return S3FileStorage()
    return LocalFileStorage()


storage: FileStorage = get_storage_backend()
