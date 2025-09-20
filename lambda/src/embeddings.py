# lambda/src/embeddings.py
import os, json, boto3

PROVIDER = os.getenv("EMBED_PROVIDER", "bedrock")  # "bedrock" or "openai"
MODEL_ID = os.getenv("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")

_bedrock = None
_openai = None


def _embed_bedrock(texts):
    global _bedrock
    if _bedrock is None:
        _bedrock = boto3.client(
            "bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-west-2")
        )
    vecs = []
    for t in texts:
        body = json.dumps({"inputText": t})
        res = _bedrock.invoke_model(modelId=MODEL_ID, body=body)
        payload = json.loads(res["body"].read())
        # Titan v2: {"embedding":[...]}
        vecs.append(payload["embedding"])
    return vecs


def _embed_openai(texts):
    # 後でOpenAIに切り替える場合用のスタブ（APIキーはSSM/ENV等で）
    # 例: from openai import OpenAI; client = OpenAI(); client.embeddings.create(model="text-embedding-3-large", input=texts)
    raise NotImplementedError("OpenAI path is not yet wired.")


def embed_texts(texts):
    if PROVIDER == "bedrock":
        return _embed_bedrock(texts)
    elif PROVIDER == "openai":
        return _embed_openai(texts)
    else:
        raise RuntimeError(f"unknown PROVIDER: {PROVIDER}")


def embed_one(text):
    return embed_texts([text])[0]
