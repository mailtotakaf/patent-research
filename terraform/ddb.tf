resource "aws_dynamodb_table" "docs_meta" {
  name         = "${local.name_prefix}-docs-meta"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "doc_id"

  attribute {
    name = "doc_id"
    type = "S"
  }
  attribute {
    name = "family_id"
    type = "S"
  }

  global_secondary_index {
    name            = "family-index"
    hash_key        = "family_id"
    projection_type = "INCLUDE"
    # non_key_attributes に列挙する分は schema 定義不要
    non_key_attributes = ["doc_id", "title"]
  }
}
