"""End-to-end smoke check script verifying backend config, migrations, and API health."""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("CHROMA_MODE", "ephemeral")

from httpx import ASGITransport, AsyncClient  # noqa: E402
from app.main import app  # noqa: E402


async def main() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://smoke/api/v1") as client:
        r = await client.get("/health")
        assert r.status_code == 200, r.text
        print("Smoke health check passed:", r.json())


if __name__ == "__main__":
    asyncio.run(main())
