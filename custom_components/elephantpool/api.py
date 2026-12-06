"""Client for an OpenAI-compatible inference API."""

from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

# Provisional until the provider's API reference can be verified.
API_BASE = "https://api.elephantpool.ai/v1"


class ApiError(Exception):
    """The provider returned an error."""


class InvalidKey(ApiError):
    """The provider rejected the API key."""


class ElephantPoolClient:
    """Use Home Assistant's HTTP session to request inference."""

    def __init__(self, session: ClientSession, key: str) -> None:
        self._session = session
        self._headers = {"Authorization": f"Bearer {key}"}

    async def _request(
        self, method: str, path: str, **kwargs: Any
    ) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                f"{API_BASE}/{path}",
                headers=self._headers,
                timeout=ClientTimeout(total=60 if method == "POST" else 15),
                allow_redirects=False,
                **kwargs,
            ) as response:
                if response.status in (401, 403):
                    raise InvalidKey
                if response.status != 200:
                    raise ApiError(f"HTTP {response.status}")
                result = await response.json()
        except (ClientError, TimeoutError, ValueError) as err:
            raise ApiError("Invalid or unavailable API response") from err
        if not isinstance(result, dict):
            raise ApiError("Expected a JSON object")
        return result

    async def models(self) -> list[str]:
        result = await self._request("GET", "models")
        if not isinstance(models := result.get("data"), list):
            raise ApiError("Invalid model list")
        return sorted(
            {
                model["id"]
                for model in models
                if isinstance(model, dict)
                and isinstance(model.get("id"), str)
                and model["id"]
            },
            key=str.casefold,
        )

    async def complete(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = await self._request("POST", "chat/completions", json=payload)
        try:
            message = result["choices"][0]["message"]
        except (IndexError, KeyError, TypeError) as err:
            raise ApiError("Missing completion message") from err
        if not isinstance(message, dict):
            raise ApiError("Invalid completion message")
        return message
