resource "aws_apigatewayv2_api" "financeiro-teste-lambda" {
  name          = "financeiro-teste-lambda"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST", "DELETE", "OPTIONS"]
    allow_headers = ["*"]
  }
}

resource "aws_apigatewayv2_stage" "default" {
  api_id = aws_apigatewayv2_api.financeiro-teste-lambda.id
  name   = "$default"

  auto_deploy = true
}


