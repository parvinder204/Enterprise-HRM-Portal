import asyncio
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from app.core.config import settings


class Storage(Protocol):
    async def save(self, data: bytes) -> str: ...
    def path(self, key: str) -> Path: ...


class LocalStorage:
    def __init__(self, root: str) -> None:
        self.root = Path(root)

    def path(self, key: str) -> Path:
        return self.root / key

    async def save(self, data: bytes) -> str:
        key = uuid4().hex
        await asyncio.to_thread(self.root.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(self.path(key).write_bytes, data)
        return key


storage: Storage = LocalStorage(settings.upload_dir)
