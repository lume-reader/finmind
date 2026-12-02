from fastapi import APIRouter
from openai import OpenAI
from pymilvus import MilvusClient
from redis.asyncio import Redis
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


def _check_llm() -> tuple[bool, str]:
    try:
        OpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=5,
        ).models.list()
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)[:300]


def _check_milvus() -> tuple[bool, str]:
    try:
        uri = f"http://{settings.milvus_host}:{settings.milvus_port}"
        MilvusClient(uri=uri).list_collections()
        return True, "ok"
    except Exception as exc:
        return False, str(exc)[:300]


async def _check_redis() -> tuple[bool, str]:
    client = Redis.from_url(settings.redis_url, socket_timeout=3)
    try:
        await client.ping()
        return True, "ok"
    except Exception as exc:
        return False, str(exc)[:300]
    finally:
        await client.aclose()


@router.get("/health")
async def health() -> dict:
    checks = {
        "llm": await run_in_threadpool(_check_llm),
        "milvus": await run_in_threadpool(_check_milvus),
        "redis": await _check_redis(),
    }
    return {
        "status": "ok" if all(ok for ok, _ in checks.values()) else "degraded",
        **{name: {"ok": ok, "detail": detail} for name, (ok, detail) in checks.items()},
    }
