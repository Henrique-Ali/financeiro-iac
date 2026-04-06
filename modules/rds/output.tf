output "secrets_arn" {
  value = aws_secretsmanager_secret.db_password.arn
}

output "rds_hostname" {
  value = aws_db_instance.main-rds.address
}
