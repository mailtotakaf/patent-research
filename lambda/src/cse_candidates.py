import os, json, logging, urllib.parse, boto3, requests
from common import get_param

log = logging.getLogger()
log.setLevel(logging.INFO)

CSE_KEY_PARAM = os.environ.get("CSE_KEY_PARAM")
CSE_CX_PARAM = os.environ.get("CSE_CX_PARAM")

BASE = "https://www.googleapis.com/customsearch/v1"


def handler(event, context):
    query = event.get("query") or event.get("q") or ""
    profile = event.get("profile", {})
    num = min(int(event.get("num", 30)), 50)
    if not query:
        return {"error": "query required"}

    key = get_param(CSE_KEY_PARAM)
    cx = get_param(CSE_CX_PARAM)

    params = {
        "key": key,
        "cx": cx,
        "q": query,
        "siteSearch": "patents.google.com",
        "num": min(num, 10),
        "start": 1,
    }

    items = []
    start = 1
    while len(items) < num:
        params["start"] = start
        r = requests.get(BASE, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        items.extend(data.get("items", []))
        if len(data.get("items", [])) < params["num"]:
            break
        start += params["num"]

    # URL→公開番号の軽い抽出（失敗は無視）
    results = []
    for it in items[:num]:
        url = it.get("link", "")
        pub = None
        try:
            # /patent/WO2019xxxxx/ のようなパターン
            parts = url.split("/patent/")
            if len(parts) > 1:
                pub = parts[1].split("/")[0]
        except Exception:
            pass
        results.append(
            {
                "title": it.get("title"),
                "url": url,
                "pub": pub,
                "snippet": it.get("snippet"),
            }
        )

    return {"candidates": results}
