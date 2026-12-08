import os
from typing import Any, Dict, Optional
import httpx


class ServiceClients:
    """Async HTTP client registry for all downstream STI agent microservices."""

    def __init__(
        self,
        urls: Optional[Dict[str, str]] = None,
        transports: Optional[Dict[str, httpx.AsyncBaseTransport]] = None,
        timeout: float = 30.0,
    ):
        defaults = {
            "solver": os.getenv("SOLVER_URL", "http://solver:3002"),
            "evaluator": os.getenv("EVALUATOR_URL", "http://evaluator:3003"),
            "diagnostician": os.getenv("DIAGNOSTICIAN_URL", "http://diagnostician:3004"),
            "explainer": os.getenv("EXPLAINER_URL", "http://explainer:3005"),
            "student_model": os.getenv("STUDENT_MODEL_URL", "http://student-model:3006"),
            "assistant": os.getenv("ASSISTANT_URL", "http://assistant:3007"),
        }
        self.urls = {**defaults, **(urls or {})}
        self.transports = transports or {}
        self.timeout = timeout

    def _make_client(self, service_name: str) -> httpx.AsyncClient:
        base_url = self.urls[service_name].rstrip("/")
        transport = self.transports.get(service_name)
        kwargs: Dict[str, Any] = {"base_url": base_url, "timeout": self.timeout}
        if transport is not None:
            kwargs["transport"] = transport
        return httpx.AsyncClient(**kwargs)

    async def request(
        self,
        service_name: str,
        method: str,
        path: str,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        async with self._make_client(service_name) as client:
            return await client.request(
                method=method,
                url=path,
                json=json_body,
                params=params,
                headers=headers,
            )

    async def check_all_health(self) -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        for name in self.urls:
            try:
                resp = await self.request(name, "GET", "/health")
                results[name] = {
                    "ok": resp.status_code == 200,
                    "status_code": resp.status_code,
                    "detail": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text,
                }
            except Exception as err:
                results[name] = {"ok": False, "error": str(err)}
        return results
