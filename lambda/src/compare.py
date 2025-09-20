# 請求項要素分解→対応表生成の雛形
import os, json, logging, boto3
from common import s3

log = logging.getLogger()
log.setLevel(logging.INFO)

# ★ 本番では Bedrock/Claude を呼び出し。ここでは雛形（要素抽出の疑似処理）

PROMPT_S3_PATH = os.environ.get("PROMPT_S3_PATH")


def handler(event, context):
    project = event.get("project_id", "demo")
    new_claim_text = event.get("new_claim_text", "")
    candidates = event.get("candidate_claims", [])  # [{doc_id, claim_no, text, url}]

    prompt = None
    if PROMPT_S3_PATH and PROMPT_S3_PATH.startswith("s3://"):
        _, path = PROMPT_S3_PATH.split("s3://", 1)
        bucket, key = path.split("/", 1)
        obj = s3.get_object(Bucket=bucket, Key=key)
        prompt = obj["Body"].read().decode("utf-8")

    # 疑似：先頭の文をA要素、残りをB要素に分割
    parts = new_claim_text.split(".")
    elements = [p.strip() for p in parts if p.strip()][:2] or [new_claim_text]

    table = []
    for e_idx, elem in enumerate(elements, start=1):
        matches = []
        for c in candidates[:5]:
            if c.get("text") and c["text"].lower()[:50] in elem.lower():
                matches.append(
                    {
                        "doc_id": c.get("doc_id"),
                        "claim_no": c.get("claim_no"),
                        "evidence": c.get("text")[:200],
                    }
                )
        table.append({"element": f"E{e_idx}", "text": elem[:200], "matches": matches})

    return {
        "elements": table,
        "note": "This is a stub. Wire to Bedrock Claude with compare_claims.md.",
    }
