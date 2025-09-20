import os, json, logging, requests
from common import get_param, put_s3_text, TABLE

log = logging.getLogger()
log.setLevel(logging.INFO)

LENS_TOKEN_PARAM = os.environ.get("LENS_TOKEN_PARAM")

LENS_API = "https://api.lens.org/patent/search"

INCLUDE = "claims,abstract,assignees,classification,bibliographic"

# 入力: { candidates: [{pub:"WO2019...", url:..., title:...}, ...], profile: {countries:[..], year_from:2018 ...} }


def handler(event, context):
    token = get_param(LENS_TOKEN_PARAM)
    cands = event.get("candidates", [])
    profile = event.get("profile", {})

    ids = [c["pub"] for c in cands if c.get("pub")]
    ids = list({i for i in ids if i})[:50]

    if not ids:
        return {"docs": []}

    # Lensのクエリ：publication idで絞る
    q = " OR ".join([f'doc_key:"{pid}"' for pid in ids])
    params = {"q": q, "size": len(ids), "include": INCLUDE}
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(LENS_API, params=params, headers=headers, timeout=30)
    r.raise_for_status()
    data = r.json()

    docs = []
    for rec in data.get("data", []):
        doc_id = rec.get("doc_key")
        # S3へ保存（正規化JSON）
        key = f"norm/{doc_id}.json"
        put_s3_text(key, json.dumps(rec, ensure_ascii=False))
        docs.append({"doc_id": doc_id, "s3": key})
        # DDBメタ（最低限）
        if TABLE:
            TABLE.put_item(
                Item={
                    "doc_id": doc_id,
                    "family_id": rec.get("family_id", ""),
                    "country": (rec.get("jurisdiction") or "").upper(),
                    "title": (rec.get("title") or ""),
                    "updated_at": __import__("datetime").datetime.utcnow().isoformat(),
                }
            )

    return {"docs": docs}
