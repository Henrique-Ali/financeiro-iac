output "lambda_invoke_arns" {
  value = aws_lambda_function.lambdas-test-terraform.invoke_arn
}
