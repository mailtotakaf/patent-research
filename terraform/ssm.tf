resource "aws_ssm_parameter" "cse_key" {
name = "/${local.name_prefix}/CSE_API_KEY"
type = "SecureString"
value = "CHANGE_ME"
}


resource "aws_ssm_parameter" "cse_cx" {
name = "/${local.name_prefix}/CSE_CX"
type = "String"
value = "customsearch_engine_id"
}


resource "aws_ssm_parameter" "lens_token" {
name = "/${local.name_prefix}/LENS_TOKEN"
type = "SecureString"
value = "CHANGE_ME"
}


resource "aws_ssm_parameter" "ops_key" {
name = "/${local.name_prefix}/OPS_TOKEN"
type = "SecureString"
value = "CHANGE_ME"
}