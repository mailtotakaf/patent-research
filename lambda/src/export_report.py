import os
from common import put_s3_text, BUCKET


def handler(event, context):
    project = event.get("project_id", "demo")
    compare = event.get("compare", {})
    elements = compare.get("elements", [])

    md = [f"# Prior Art Report: {project}", "", "## Element Mapping", ""]
    for row in elements:
        md.append(f"### {row['element']} : {row['text']}")
        for m in row.get("matches", []):
            md.append(f"- {m['doc_id']} (claim {m['claim_no']}): {m['evidence']}")
        md.append("")

    key = f"reports/{project}.md"
    put_s3_text(key, "\n".join(md), content_type="text/markdown")
    return {"report_s3": f"s3://{BUCKET}/{key}"}
