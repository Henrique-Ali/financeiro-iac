data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/lambdas/${var.name}.py"
  output_path = "${path.module}/zips/${var.name}.zip"

}

resource "aws_lambda_function" "lambdas-test-terraform" {
  function_name    = var.name
  role             = var.lambda_iam_arn
  filename         = data.archive_file.lambda_zip.output_path
  handler          = "${var.name}.lambda_handler"
  runtime          = "python3.14"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  vpc_config {
    security_group_ids = [var.sg_id]
    subnet_ids         = var.subnet_ids
  }

  layers  = [var.layers_arn]
  timeout = 10

  environment {
    variables = var.env_variables
  }
}

resource "aws_lambda_permission" "api_gateway" {
  count         = var.create_api_permission ? 1 : 0
  statement_id  = "AllowInvokeFromAPIGateway-${var.name}"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.lambdas-test-terraform.function_name
  principal     = "apigateway.amazonaws.com"

  source_arn = "${var.api_arn}/*/*"
  depends_on = [aws_lambda_function.lambdas-test-terraform]
}

