resource "aws_apigatewayv2_api" "patent_api" {
  name          = "${local.name_prefix}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins  = ["*"]              # 必要なら "https://patent-research-dev-data.s3-website-us-west-2.amazonaws.com"
    allow_methods  = ["POST", "OPTIONS"]
    allow_headers  = ["content-type"]
    max_age        = 86400
  }
}

resource "aws_apigatewayv2_integration" "cse_integration" {
  api_id           = aws_apigatewayv2_api.patent_api.id
  integration_type = "AWS_PROXY"
  integration_uri  = aws_lambda_function.cse_candidates.arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "cse_route" {
  api_id    = aws_apigatewayv2_api.patent_api.id
  route_key = "POST /search"
  target    = "integrations/${aws_apigatewayv2_integration.cse_integration.id}"
}

resource "aws_apigatewayv2_stage" "prod" {
  api_id      = aws_apigatewayv2_api.patent_api.id
  name        = "prod"
  auto_deploy = true
}

# Lambda 側に API Gateway 呼び出し権限を追加
resource "aws_lambda_permission" "allow_apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.cse_candidates.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.patent_api.execution_arn}/*/*"
}

output "api_endpoint" {
  value = "${aws_apigatewayv2_api.patent_api.api_endpoint}/prod/search"
}

resource "aws_apigatewayv2_api" "search_api" {
  name          = "${local.name_prefix}-search-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"] # 後で S3 ウェブサイトURLに絞るのが安全
    allow_methods = ["POST", "OPTIONS"]
    allow_headers = ["content-type"]
  }
}

resource "aws_apigatewayv2_integration" "search_integration" {
  api_id                 = aws_apigatewayv2_api.search_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.search_similar.invoke_arn
  integration_method     = "POST"
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "search_route" {
  api_id    = aws_apigatewayv2_api.search_api.id
  route_key = "POST /search"
  target    = "integrations/${aws_apigatewayv2_integration.search_integration.id}"
}

resource "aws_apigatewayv2_stage" "search_stage" {
  api_id      = aws_apigatewayv2_api.search_api.id
  name        = "$default"
  auto_deploy = true
}

# Lambda invoke 権限
resource "aws_lambda_permission" "search_apigw_invoke" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.search_similar.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.search_api.execution_arn}/*/*"
}
