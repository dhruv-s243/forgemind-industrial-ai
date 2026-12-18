import os
import shutil
import tempfile
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Configure isolated test environment BEFORE importing app modules
_TEST_TMP = Path(tempfile.mkdtemp(prefix="ind_ai_test_"))
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(_TEST_TMP / 'test.db').as_posix()}"
os.environ["SYNC_DATABASE_URL"] = f"sqlite:///{(_TEST_TMP / 'test.db').as_posix()}"
os.environ["CHROMA_MODE"] = "ephemeral"
os.environ["CHROMA_PERSIST_DIR"] = str(_TEST_TMP / "chroma")
os.environ["UPLOAD_DIR"] = str(_TEST_TMP / "uploads")
os.environ["REPORTS_DIR"] = str(_TEST_TMP / "reports")
os.environ["LLM_PROVIDER"] = "local_rule"
os.environ["EMBEDDING_PROVIDER"] = "deterministic"
os.environ["SAP_ADAPTER_MODE"] = "mock"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-automated-tests-at-least-32-chars"

from app.ai.embeddings.provider import get_embedding_provider  # noqa: E402
from app.ai.rag.service import reset_chroma_client  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.seed import seed_initial_data  # noqa: E402
from app.database.session import get_engine, get_session_factory, reset_engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_env() -> AsyncGenerator[None, None]:
    get_settings.cache_clear()
    get_embedding_provider.cache_clear()
    reset_chroma_client()
    await reset_engine()

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    async with factory() as session:
        await seed_initial_data(session)

    yield

    await reset_engine()
    shutil.rmtree(_TEST_TMP, ignore_errors=True)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver/api/v1",
    ) as ac:
        yield ac


async def login_and_headers(client: AsyncClient, username: str, password: str) -> dict[str, str]:
    resp = await client.post(
        "/auth/login",
        json={"username_or_email": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient) -> dict[str, str]:
    settings = get_settings()
    return await login_and_headers(
        client, settings.bootstrap_admin_username, settings.bootstrap_admin_password
    )
