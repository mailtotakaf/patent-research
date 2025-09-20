resource "aws_s3_bucket" "data_bucket" {
bucket = "${local.name_prefix}-data"
}


resource "aws_s3_bucket_versioning" "data" {
bucket = aws_s3_bucket.data_bucket.id
versioning_configuration { status = "Enabled" }
}


resource "aws_s3_bucket_server_side_encryption_configuration" "data" {
bucket = aws_s3_bucket.data_bucket.id
rule {
apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
}
}


# 便宜上、バケット名のみ。プレフィックス運用：raw/, norm/, reports/