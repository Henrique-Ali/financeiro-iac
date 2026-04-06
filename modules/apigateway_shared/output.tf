output "api_arn" {
  value = aws_apigatewayv2_api.financeiro-teste-lambda.execution_arn
}

output "api_endpoint" {
  value = aws_apigatewayv2_api.financeiro-teste-lambda.api_endpoint
}

output "api_id" {
  value = aws_apigatewayv2_api.financeiro-teste-lambda.id
}
