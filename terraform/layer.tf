data "archive_file" "pydeps_zip" {
  type        = "zip"
  source_dir  = "../lambda/layer" # ← ここ重要（python/ごとzipに入る）
  output_path = "../lambda/dist/pydeps.zip"
}

resource "aws_lambda_layer_version" "pydeps" {
  filename            = data.archive_file.pydeps_zip.output_path
  layer_name          = "${local.name_prefix}-pydeps"
  compatible_runtimes = ["python3.12"]
  description         = "Third-party Python deps (requests, PyYAML)"
}
