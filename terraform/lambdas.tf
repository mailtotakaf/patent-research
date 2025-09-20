data "archive_file" "src_zip" {
  type        = "zip"
  source_dir  = "../lambda/src"
  output_path = "../lambda/dist/src.zip"
}

resource "aws_lambda_function" "cse_candidates" {
  function_name = "${local.name_prefix}-cse-candidates"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "cse_candidates.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 20
  environment {
    variables = {
      S3_BUCKET     = aws_s3_bucket.data_bucket.id
      DDB_TABLE     = aws_dynamodb_table.docs_meta.id
      CSE_KEY_PARAM = aws_ssm_parameter.cse_key.name
      CSE_CX_PARAM  = aws_ssm_parameter.cse_cx.name
    }
  }
  publish = true

  layers = [aws_lambda_layer_version.pydeps.arn]
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_lambda_function" "index_claims" {
  function_name = "${local.name_prefix}-index-claims"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "index_claims.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 180
  memory_size  = 512
  environment {
    variables = {
      INDEX_PREFIX        = "${local.project}-${local.env}-"
      S3_BUCKET           = aws_s3_bucket.data_bucket.id
    }
  }
  publish = true

  layers = [aws_lambda_layer_version.pydeps.arn]
  lifecycle {
    ignore_changes = [last_modified]
  }
}

resource "aws_lambda_function" "compare" {
  function_name = "${local.name_prefix}-compare"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "compare.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 60
  environment {
    variables = {
      PROMPT_S3_PATH = "s3://${aws_s3_bucket.data_bucket.id}/prompts/compare_claims.md"
      S3_BUCKET      = aws_s3_bucket.data_bucket.id
    }
  }
  publish = true

  layers = [aws_lambda_layer_version.pydeps.arn]
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_lambda_function" "export" {
  function_name = "${local.name_prefix}-export"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "export_report.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 30
  environment {
    variables = {
      S3_BUCKET = aws_s3_bucket.data_bucket.id
    }
  }
  publish = true

  layers = [aws_lambda_layer_version.pydeps.arn]
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_lambda_function" "build_embeddings" {
  function_name = "${local.name_prefix}-build-embeddings"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "build_embeddings.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 300

  environment {
    variables = {
      S3_BUCKET       = aws_s3_bucket.data_bucket.id
      EMBED_PROVIDER  = "bedrock"
      EMBED_MODEL_ID  = "amazon.titan-embed-text-v2:0"
    }
  }

  publish = true
  layers  = [aws_lambda_layer_version.pydeps.arn]
}

resource "aws_lambda_function" "search_similar" {
  function_name = "${local.name_prefix}-search-similar"
  role          = aws_iam_role.lambda_exec.arn
  runtime       = "python3.12"
  handler       = "search_similar.handler"
  filename      = data.archive_file.src_zip.output_path

  source_code_hash = filebase64sha256(data.archive_file.src_zip.output_path)

  timeout = 60

  environment {
    variables = {
      S3_BUCKET       = aws_s3_bucket.data_bucket.id
      EMBED_PROVIDER  = "bedrock"
      EMBED_MODEL_ID  = "amazon.titan-embed-text-v2:0"
      TOPK            = "20"
    }
  }

  publish = true
  layers  = [aws_lambda_layer_version.pydeps.arn]
}
