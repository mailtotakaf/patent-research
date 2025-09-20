# 依存関係zip（requirementsはローカルでビルド or Lambda Layerに分離してもOK）
data "archive_file" "src_zip" {
type = "zip"
source_dir = "../lambda/src"
output_path = "../lambda/dist/src.zip"
}


resource "aws_lambda_function" "cse_candidates" {
function_name = "${local.name_prefix}-cse-candidates"
role = aws_iam_role.lambda_exec.arn
runtime = "python3.12"
handler = "cse_candidates.handler"
filename = data.archive_file.src_zip.output_path
timeout = 20
environment {
variables = {
S3_BUCKET = aws_s3_bucket.data_bucket.id
DDB_TABLE = aws_dynamodb_table.docs_meta.id
CSE_KEY_PARAM = aws_ssm_parameter.cse_key.name
CSE_CX_PARAM = aws_ssm_parameter.cse_cx.name
}
}
}


resource "aws_lambda_function" "hydrate_lens" {
function_name = "${local.name_prefix}-hydrate-lens"
role = aws_iam_role.lambda_exec.arn
runtime = "python3.12"
handler = "hydrate_lens.handler"
filename = data.archive_file.src_zip.output_path
timeout = 60
environment {
variables = {
S3_BUCKET = aws_s3_bucket.data_bucket.id
DDB_TABLE = aws_dynamodb_table.docs_meta.id
LENS_TOKEN_PARAM = aws_ssm_parameter.lens_token.name
}
}
}


resource "aws_lambda_function" "index_claims" {
function_name = "${local.name_prefix}-index-claims"
role = aws_iam_role.lambda_exec.arn
runtime = "python3.12"
handler = "index_claims.handler"
filename = data.archive_file.src_zip.output_path
timeout = 60
environment {
variables = {
OPENSEARCH_ENDPOINT = aws_opensearch_domain.claims.endpoint
INDEX_PREFIX = "${local.project}-${local.env}-"
}
}
}


resource "aws_lambda_function" "compare" {
function_name = "${local.name_prefix}-compare"
role = aws_iam_role.lambda_exec.arn
runtime = "python3.12"
handler = "compare.handler"
filename = data.archive_file.src_zip.output_path
timeout = 60
environment {
variables = {
PROMPT_S3_PATH = "s3://${aws_s3_bucket.data_bucket.id}/prompts/compare_claims.md"
}
}
}


resource "aws_lambda_function" "export" {
function_name = "${local.name_prefix}-export"
role = aws_iam_role.lambda_exec.arn
runtime = "python3.12"
handler = "export_report.handler"
filename = data.archive_file.src_zip.output_path
timeout = 30
environment {
variables = {
S3_BUCKET = aws_s3_bucket.data_bucket.id
}
}
}