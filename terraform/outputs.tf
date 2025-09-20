output "s3_bucket" {
  value = aws_s3_bucket.data_bucket.id
}

output "ddb_table" {
  value = aws_dynamodb_table.docs_meta.id
}

output "state_machine_arn" {
  value = aws_sfn_state_machine.project_pipeline.arn
}

output "search_api_endpoint" {
  value = aws_apigatewayv2_api.search_api.api_endpoint
}