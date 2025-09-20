# lambda/src/search_similar.py
import os, json, boto3, io
from embeddings import embed_one
import numpy as np

s3 = boto3.client("s3")
BUCKET = os.environ["S3_BUCKET"]


def _load_index(project):
    emb_obj = s3.get_object(Bucket=BUCKET, Key=f"embeddings/{project}/index.npy")
    V = np.load(io.BytesIO(emb_obj["Body"].read()))
    meta_obj = s3.get_object(Bucket=BUCKET, Key=f"embeddings/{project}/meta.jsonl")
    metas = [
        json.loads(l)
        for l in meta_obj["Body"].read().decode().splitlines()
        if l.strip()
    ]
    return V, metas


def handler(event, context):
    # API GW(HTTP API/Lambda Proxy)想定
    is_apigw = "requestContext" in event and "http" in event["requestContext"]
    if is_apigw:
        body = event.get("body") or "{}"
        q = json.loads(body).get("query", "").strip()
        project = json.loads(body).get("project_id", "demo").strip()
    else:
        q = (event.get("query") or "").strip()
        project = (event.get("project_id") or "demo").strip()

    if not q:
        resp = {"items": []}
        return _ok(resp) if is_apigw else resp

    qv = np.array(embed_one(q), dtype=np.float32)
    V, metas = _load_index(project)

    # cosine
    qn = qv / (np.linalg.norm(qv) + 1e-9)
    Vn = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
    score = Vn @ qn  # (N,)
    topk = int(os.getenv("TOPK", "20"))
    idx = np.argsort(-score)[:topk]

    items = []
    for i in idx:
        m = metas[i]
        items.append(
            {
                "title": m.get("title") or m.get("id"),
                "url": m.get("url"),
                "pub": m.get("id"),
                "score": float(score[i]),
            }
        )

    resp = {"items": items}
    return _ok(resp) if is_apigw else resp


def _ok(obj):
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(obj, ensure_ascii=False),
    }
