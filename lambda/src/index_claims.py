import os, json, logging, boto3, re, html, requests
from common import s3

log = logging.getLogger()
log.setLevel(logging.INFO)

INDEX_PREFIX = os.environ.get("INDEX_PREFIX", "claims-")
BUCKET = os.environ.get("S3_BUCKET", "")

# --- SigV4 認証つき OpenSearch クライアント ---
region = os.environ.get("AWS_REGION", "us-west-2")
credentials = boto3.Session().get_credentials()


def _clean(t: str) -> str:
    t = html.unescape(t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def fetch_from_google_patents(pub: str) -> dict:
    """
    極めて簡易なスクレイパ（MVP用）:
      - タイトル/アブストラクト: meta/itemprop から推定
      - 請求項: claims セクションのテキストを素朴に抽出
    取れない場合は空で返す（上流でフォールバック）
    """
    url = f"https://patents.google.com/patent/{pub}/en"
    headers = {"User-Agent": "Mozilla/5.0 (MVP bot)"}
    r = requests.get(url, timeout=8, headers=headers)
    r.raise_for_status()
    H = r.text

    # title / abstract（素朴に itemprop を拾う）
    title = None
    m = re.search(r'itemprop="title"[^>]*content="([^"]+)"', H, re.I)
    if m:
        title = _clean(m.group(1))
    if not title:
        m = re.search(r"<title>([^<]+)</title>", H, re.I)
        if m:
            title = _clean(m.group(1))

    abstract = None
    m = re.search(r'itemprop="abstract"[^>]*>(.*?)</section>', H, re.I | re.S)
    if m:
        abstract = _clean(m.group(1))

    # claims
    claims = []
    sec = None
    m = re.search(r'itemprop="claims"[^>]*>(.*?)</section>', H, re.I | re.S)
    if m:
        sec = m.group(1)
    if sec:
        # 代表的な構造: <claim-text> or class="claim-text"
        parts = re.split(
            r'<claim-text[^>]*>|<div[^>]+class="[^"]*claim-text[^"]*"[^>]*>',
            sec,
            flags=re.I,
        )
        # 先頭はセクションヘッダなのでスキップ
        for p in parts[1:]:
            t = _clean(p)
            if t:
                claims.append({"text": t})

    # 年（publication_dateから取れないので URL / page から推定はせず None）
    return {
        "doc_key": pub,
        "title": title or pub,
        "abstract": abstract or "",
        "claims": claims,
        "url": url,
    }


def handler(event, context):
    """
    期待入力（Step Functionsから）:
      {
        "project_id": "vision-202509",
        "candidates": { "candidates": [ { "pub": "WO2019....", "url": "...", "title": "...", "snippet": "..." }, ... ] }
      }
    """
    # CSEの出力に合わせる
    cands_wrapper = event.get("candidates") or {}
    candidates = cands_wrapper.get("candidates") or []

    # pub が抽出できたものだけ対象
    pubs = [c.get("pub") for c in candidates if c.get("pub")]
    pubs = list(dict.fromkeys(pubs))  # unique & order
    pubs = pubs[:8]  # ← 上限（必要なら 5〜10 くらいに）

    total = 0
    for pub in pubs:
        try:
            rec = fetch_from_google_patents(pub)
        except Exception as e:
            log.warning(f"fetch failed for {pub}: {e}")
            # 取れない場合はタイトルのみで1件だけでも入れておく（MVPフォールバック）
            rec = {
                "doc_key": pub,
                "title": pub,
                "abstract": "",
                "claims": [],
                "url": f"https://patents.google.com/patent/{pub}/en",
            }

        # 保存（任意）：S3に正規化JSONを置く
        if BUCKET:
            s3.put_object(
                Bucket=BUCKET,
                Key=f"norm/{pub}.json",
                Body=json.dumps(rec, ensure_ascii=False).encode("utf-8"),
                ContentType="application/json; charset=utf-8",
            )

        title = rec.get("title") or ""
        claims = rec.get("claims") or []

        if not claims:
            # クレームが取れなかった場合は、タイトルを1件だけ “疑似クレーム” として入れておく
            claims = [{"text": title}]

        for i, cl in enumerate(claims, start=1):
            total += 1

    return {"indexed": total}
