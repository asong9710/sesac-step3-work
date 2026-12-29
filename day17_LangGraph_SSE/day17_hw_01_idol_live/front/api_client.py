"""Small HTTP client for the virtual idol API."""

from __future__ import annotations

from collections.abc import Iterator
from json import loads as json_loads
from typing import Any
from urllib.parse import urljoin

import httpx

API_BASE_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT_SECONDS = 120.0
# 스트림에서는 이벤트 사이의 간격에 걸립니다. 사진 생성 제한(180초)과 같은 값으로 둡니다
STREAM_TIMEOUT_SECONDS = 180.0


class ApiError(Exception):
    def __init__(self, status_code: int, detail: Any):
        self.status_code = status_code
        self.detail = detail
        super().__init__(format_detail(detail))


class ApiConnectionError(Exception):
    pass


def format_detail(detail: Any) -> str:
    if isinstance(detail, list):
        messages = [item.get("msg", str(item)) for item in detail if isinstance(item, dict)]
        return "; ".join(messages) or str(detail)
    if isinstance(detail, dict):
        return str(detail.get("message") or detail.get("detail") or detail)
    return str(detail or "요청을 처리하지 못했습니다.")


def api_request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    params: dict[str, Any] | None = None,
    json: dict[str, Any] | None = None,
) -> Any:
    url = urljoin(f"{API_BASE_URL.rstrip('/')}/", path.lstrip("/"))
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        response = httpx.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except httpx.TimeoutException as exc:
        raise ApiConnectionError("요청 시간이 2분을 넘었습니다.") from exc
    except httpx.RequestError as exc:
        raise ApiConnectionError("API 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해 주세요.") from exc

    if not response.is_success:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise ApiError(response.status_code, detail)

    if response.status_code == 204 or not response.content:
        return None
    return response.json()


def api_stream(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: dict[str, Any] | None = None,
) -> Iterator[tuple[str, Any]]:
    """SSE 응답을 읽어 (이벤트 이름, 내용) 을 차례로 돌려줍니다.

    이벤트를 보내기 전의 401, 404, 422 는 api_request 와 똑같이 ApiError 로 올립니다.
    """
    url = urljoin(f"{API_BASE_URL.rstrip('/')}/", path.lstrip("/"))
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        with httpx.stream(
            method,
            url,
            headers=headers,
            json=json,
            timeout=STREAM_TIMEOUT_SECONDS,
        ) as response:
            if not response.is_success:
                response.read()
                try:
                    detail = response.json().get("detail", response.text)
                except ValueError:
                    detail = response.text
                raise ApiError(response.status_code, detail)

            name = "message"
            for line in response.iter_lines():
                if not line or line.startswith(":"):
                    continue
                if line.startswith("event:"):
                    name = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    raw = line.split(":", 1)[1].strip()
                    try:
                        yield name, json_loads(raw)
                    except ValueError:
                        yield name, {"text": raw}
    except httpx.TimeoutException as exc:
        raise ApiConnectionError("아이돌의 답이 제때 오지 않았습니다.") from exc
    except httpx.RequestError as exc:
        raise ApiConnectionError("API 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해 주세요.") from exc


def image_url(path: str | None) -> str | None:
    if not path:
        return None
    return urljoin(f"{API_BASE_URL.rstrip('/')}/", path.lstrip("/"))
