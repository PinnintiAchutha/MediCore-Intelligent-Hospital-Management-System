"""Pytest configuration ensuring ai_service package root is on sys.path and providing ASGISyncClient."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest

AI_SERVICE_ROOT = Path(__file__).resolve().parent.parent
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.main import app  # noqa: E402
from app.training.train_all import ensure_models_trained  # noqa: E402


class ASGISyncClient:
    """Synchronous HTTP client backed by httpx.ASGITransport + asyncio.run."""

    def __init__(self, asgi_app=app, base_url: str = "http://testserver") -> None:
        self.asgi_app = asgi_app
        self.base_url = base_url

    def __enter__(self) -> ASGISyncClient:
        ensure_models_trained()
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _call() -> httpx.Response:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.asgi_app),
                base_url=self.base_url,
            ) as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self._request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self._request("POST", url, **kwargs)


@pytest.fixture(scope="session")
def ai_client() -> ASGISyncClient:
    ensure_models_trained()
    return ASGISyncClient()
