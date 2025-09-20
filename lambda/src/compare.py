import os, json, logging
from common import s3, BUCKET

log = logging.getLogger()
log.setLevel(logging.INFO)
PROMPT_S3_PATH = os.environ.get("PROMPT_S3_PATH")


def handler(event, context):
    project = event.get("project_id", "demo")
    new_claim_text = event.get(
        "new_claim_text", "A system comprising ... . The camera captures images ... ."
    )
    candidates = event.get("candidate_claims", [])

    prompt = None
    if PROMPT_S3_PATH and PROMPT_S3_PATH.startswith("s3://"):
        _, path = PROMPT_S3_PATH.split("s3://", 1)
        bucket, key = path.split("/", 1)
        obj = s3.get_object(Bucket=bucket, Key=key)
        prompt = obj["Body"].read().decode("utf-8")

    parts = [p.strip() for p in new_claim_text.split(".") if p.strip()]
    elements = parts[:2] if len(parts) >= 2 else [new_claim_text]

    table = []
    for e_idx, elem in enumerate(elements, start=1):
        matches = []
        for c in candidates[:5]:
            t = (c.get("text") or "")[:200]
            if t and any(w in elem.lower() for w in t.lower().split()[:5]):
                matches.append(
                    {
                        "doc_id": c.get("doc_id"),
                        "claim_no": c.get("claim_no"),
                        "evidence": t,
                    }
                )
        table.append({"element": f"E{e_idx}", "text": elem[:200], "matches": matches})

    return {"elements": table, "note": "Stub compare. Wire up Bedrock + prompts."}
