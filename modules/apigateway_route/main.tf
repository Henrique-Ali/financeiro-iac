resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id                 = var.gateway_id
  integration_type       = "AWS_PROXY"
  payload_format_version = "2.0"
  integration_uri        = var.lambda_invoke_arn

  integration_method   = "POST"
  timeout_milliseconds = 3000
}

resource "aws_apigatewayv2_route" "lambda-route-test" {
  api_id     = var.gateway_id
  for_each   = toset(var.route)
  route_key  = each.key
  target     = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
  depends_on = [aws_apigatewayv2_integration.lambda_integration]
}
