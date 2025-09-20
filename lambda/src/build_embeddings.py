# lambda/src/build_embeddings.py
import os, json, boto3, io
from embeddings import embed_texts
import numpy as np

s3 = boto3.client("s3")
BUCKET = os.environ["S3_BUCKET"]


def handler(event, context):
    project = (event.get("project_id") or "demo").strip()
    # 1) norm/*.json を列挙
    objs = s3.list_objects_v2(Bucket=BUCKET, Prefix="norm/")
    items = []
    for o in objs.get("Contents", []):
        key = o["Key"]
        if not key.endswith(".json"):
            continue
        body = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode("utf-8")
        rec = json.loads(body)
        doc_key = rec.get("doc_key") or key.split("/")[-1].replace(".json", "")
        title = rec.get("title") or doc_key
        claims = rec.get("claims") or []
        # 代表テキスト（タイトル＋先頭請求項）※お好みで
        rep = title
        if claims:
            rep += " " + (claims[0].get("text") or "")
        url = rec.get("url") or f"https://patents.google.com/patent/{doc_key}/en"
        items.append({"id": doc_key, "text": rep[:4000], "title": title, "url": url})

    if not items:
        return {"ok": True, "indexed": 0}

    # 2) 埋め込み化
    texts = [it["text"] for it in items]
    vecs = embed_texts(texts)  # [[d], [d], ...]
    V = np.array(vecs, dtype=np.float32)

    # 3) S3 保存
    # embeddings/{project}/index.npy
    buf = io.BytesIO()
    np.save(buf, V)
    buf.seek(0)
    s3.put_object(
        Bucket=BUCKET, Key=f"embeddings/{project}/index.npy", Body=buf.getvalue()
    )

    # embeddings/{project}/meta.jsonl
    meta_lines = []
    for i, it in enumerate(items):
        meta_lines.append(
            json.dumps(
                {"i": i, "id": it["id"], "title": it["title"], "url": it["url"]},
                ensure_ascii=False,
            )
        )
    s3.put_object(
        Bucket=BUCKET,
        Key=f"embeddings/{project}/meta.jsonl",
        Body=("\n".join(meta_lines)).encode("utf-8"),
    )

    return {"ok": True, "project": project, "indexed": len(items), "dim": V.shape[1]}
