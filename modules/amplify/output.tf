output "amplify_app_url" {
  value       = aws_amplify_app.amplify.default_domain
  description = "A URL padrao gerada para o site no Amplify"
}
output "amplify_branch_url" {
  value       = "https://${aws_amplify_branch.main.branch_name}.${aws_amplify_app.amplify.default_domain}"
  description = "A URL especifica da branch main"
}
