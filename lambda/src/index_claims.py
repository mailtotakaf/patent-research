import os, json, logging, boto3, requests
from opensearchpy import OpenSearch
from common import s3

log = logging.getLogger()
log.setLevel(logging.INFO)
OS_ENDPOINT = os.environ["OPENSEARCH_ENDPOINT"]
INDEX_PREFIX = os.environ.get("INDEX_PREFIX", "claims-")

client = OpenSearch(
    hosts=[{"host": OS_ENDPOINT, "port": 443, "use_ssl": True}], http_compress=True
)


def ensure_index(name: str):
    if client.indices.exists(index=name):
        return
    body = {
        "settings": {"index": {"knn": True}},
        "mappings": {
            "properties": {
                "doc_id": {"type": "keyword"},
                "family_id": {"type": "keyword"},
                "claim_no": {"type": "integer"},
                "title": {"type": "text"},
                "abstract": {"type": "text"},
                "text": {"type": "text"},
                "ipc": {"type": "keyword"},
                "cpc": {"type": "keyword"},
                "assignee": {"type": "keyword"},
                "year": {"type": "integer"},
                # ベクタはMVPでは省略（後で追加）
            }
        },
    }
    client.indices.create(index=name, body=body)


def handler(event, context):
    project = event.get("project_id", "demo")
    index = f"{INDEX_PREFIX}{project}"
    ensure_index(index)

    docs = event.get("docs", [])
    count = 0
    for d in docs:
        key = d.get("s3")
        if not key:
            continue
        obj = s3.get_object(Bucket=os.environ.get("S3_BUCKET"), Key=key)
        rec = json.loads(obj["Body"].read())
        title = rec.get("title") or ""
        abstract = rec.get("abstract") or ""
        claims = rec.get("claims") or []
        ipc = rec.get("classification", {}).get("ipc", [])
        cpc = rec.get("classification", {}).get("cpc", [])
        assignees = [
            a.get("name") for a in (rec.get("assignees") or []) if a.get("name")
        ]

        for i, cl in enumerate(claims, start=1):
            body = {
                "doc_id": rec.get("doc_key"),
                "family_id": rec.get("family_id"),
                "claim_no": i,
                "title": title,
                "abstract": abstract,
                "text": (cl.get("text") if isinstance(cl, dict) else str(cl))[:8000],
                "ipc": ipc,
                "cpc": cpc,
                "assignee": assignees[0] if assignees else None,
                "year": (
                    int((rec.get("publication_date") or "0000")[:4])
                    if rec.get("publication_date")
                    else None
                ),
            }
            client.index(index=index, id=f"{rec.get('doc_key')}-c{i}", body=body)
            count += 1

    return {"indexed": count, "index": index}
