resource "aws_iam_role" "amplify_role" {
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "amplify.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "amplify_policy" {
  role       = aws_iam_role.amplify_role.name
  policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

resource "aws_amplify_app" "amplify" {
  name                 = "financeiro_app"
  repository           = var.repository_front
  access_token         = var.token
  iam_service_role_arn = aws_iam_role.amplify_role.arn
  environment_variables = {
    VITE_API_BASE_URL = var.api_endpoint
  }
  custom_rule {
    source = "/^[^.]+$|\\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|ttf|map|json)$)([^.]+$)/>"
    status = "200"
    target = "/index.html"
  }
}

resource "aws_amplify_branch" "main" {
  app_id            = aws_amplify_app.amplify.id
  branch_name       = "main"
  enable_auto_build = true
}

