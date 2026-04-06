resource "aws_secretsmanager_secret" "jwt_secret_key" {
  name = "financeiro/jwt/secret_key"
}

resource "aws_secretsmanager_secret_version" "db_password" {
  secret_id     = aws_secretsmanager_secret.jwt_secret_key.id
  secret_string = var.secret_key
}

data "archive_file" "libs_zip" {
  type        = "zip"
  source_dir  = "${path.module}/librarys"
  output_path = "${path.module}/zips/infra_layer.zip"
}

resource "aws_lambda_layer_version" "layers" {
  filename            = data.archive_file.libs_zip.output_path
  layer_name          = "financeiro-libs"
  compatible_runtimes = ["python3.14"]
  source_code_hash    = data.archive_file.libs_zip.output_base64sha256
}

resource "aws_iam_role" "financeiro-lambda-role" {
  name = "financeiro-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_secrets_policy" {
  name = "lambda_secrets_policy"
  role = aws_iam_role.financeiro-lambda-role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action   = "secretsmanager:GetSecretValue"
        Effect   = "Allow"
        Resource = var.secrets_arn
      },
      {
        Action   = "secretsmanager:GetSecretValue"
        Effect   = "Allow"
        Resource = aws_secretsmanager_secret.jwt_secret_key.arn
      },
      {
        Action   = "kms:Decrypt"
        Effect   = "Allow"
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy" "DynamoDB_Acess_policy" {
  name = "DynamoDB_Acess_policy"
  role = aws_iam_role.financeiro-lambda-role.id

  policy = jsonencode({
    Version : "2012-10-17",
    Statement : [
      {
        Effect : "Allow",
        Action : [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:Query",
          "dynamodb:UpdateItem",
          "dynamodb:Scan",
          "dynamodb:DeleteItem"
        ],
        Resource : [
          "arn:aws:dynamodb:*:*:table/*",
          "arn:aws:dynamodb:*:*:table/*/index/*"
        ]
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "anexar" {
  count      = length(var.policies)
  role       = aws_iam_role.financeiro-lambda-role.name
  policy_arn = var.policies[count.index]
}
