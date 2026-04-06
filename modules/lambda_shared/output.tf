output "lambda_iam_arn" {
  value = aws_iam_role.financeiro-lambda-role.arn
}

output "layers_arn" {
  value = aws_lambda_layer_version.layers.arn
}
