# cse_candidates.py
import os, re, json, logging, base64
import requests
from urllib.parse import urlencode, urlparse
from common import get_param  # ← SSMから値を取るあなたのヘルパ

log = logging.getLogger()
log.setLevel(logging.INFO)

CSE_KEY_PARAM = os.environ.get("CSE_KEY_PARAM")
CSE_CX_PARAM = os.environ.get("CSE_CX_PARAM")
BASE = "https://www.googleapis.com/customsearch/v1"


def _extract_pub(url: str) -> str | None:
    """
    Google Patents のURLから公報番号っぽい部分を抜く（ざっくり）
    例: https://patents.google.com/patent/WO2019123456/en → WO2019123456
    """
    try:
        path = urlparse(url).path
        m = re.search(r"/patent/([^/]+)/", path)
        return m.group(1) if m else None
    except Exception:
        return None


def _core(event: dict) -> dict:
    # 入力
    query = (event.get("query") or "").strip()
    page = int(event.get("page") or 1)  # 1..10 くらい
    size = int(event.get("size") or 10)  # 1..10

    if not query:
        return {"candidates": [], "page": page, "size": size}

    # SSMからAPIキーとCXを取得
    if not CSE_KEY_PARAM or not CSE_CX_PARAM:
        raise RuntimeError(
            "CSE_KEY_PARAM / CSE_CX_PARAM が未設定です（Lambda の環境変数）"
        )

    key = get_param(CSE_KEY_PARAM, decrypt=True)
    cx = get_param(CSE_CX_PARAM, decrypt=False)

    if not key or key == "CHANGE_ME":
        raise RuntimeError("CSE API Key が未設定です（SSMを更新してください）")
    if not cx or cx == "customsearch_engine_id":
        raise RuntimeError("CSE CX が未設定です（SSMを更新してください）")

    # Google CSE (Custom Search JSON API)
    q = {
        "key": key,
        "cx": cx,
        "q": query,
        "siteSearch": "patents.google.com",
        "num": min(max(size, 1), 10),
        "start": max((page - 1) * size + 1, 1),
    }
    url = f"{BASE}?{urlencode(q)}"
    log.info(f"CSE GET {url}")

    r = requests.get(url, timeout=20)
    r.raise_for_status()
    data = r.json()

    items = data.get("items") or []
    candidates = []
    for it in items:
        link = it.get("link") or it.get("formattedUrl")
        title = it.get("title")
        snippet = it.get("snippet")
        pub = _extract_pub(link or "")
        candidates.append(
            {
                "pub": pub,
                "title": title,
                "url": link,
                "snippet": snippet,
            }
        )

    return {
        "candidates": candidates,
        "page": page,
        "size": size,
    }


def handler(event, context):
    # API Gateway (HTTP API/Lambda proxy) からの呼び出しか判定
    is_apigw = (
        isinstance(event, dict)
        and "requestContext" in event
        and event["requestContext"].get("http")
    )

    try:
        if is_apigw:
            body = event.get("body")
            if body and event.get("isBase64Encoded"):
                body = base64.b64decode(body).decode("utf-8")
            payload = json.loads(body or "{}")
            result = _core(payload)
            return {
                "statusCode": 200,
                "headers": {
                    "Content-Type": "application/json; charset=utf-8",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                    "Access-Control-Allow-Methods": "POST,OPTIONS",
                },
                "body": json.dumps(result, ensure_ascii=False),
            }
        else:
            # 直invoke / Step Functions
            return _core(event or {})
    except Exception as e:
        log.exception("cse_candidates error")
        if is_apigw:
            return {
                "statusCode": 500,
                "headers": {
                    "Content-Type": "application/json; charset=utf-8",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({"error": str(e)}, ensure_ascii=False),
            }
        raise
