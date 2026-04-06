resource "random_password" "db_password" {
  length           = 16
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

resource "aws_secretsmanager_secret" "db_password" {
  name = "financeiro/db/password"
}

resource "aws_secretsmanager_secret_version" "db_password" {
  secret_id     = aws_secretsmanager_secret.db_password.id
  secret_string = random_password.db_password.result
}

resource "aws_db_subnet_group" "main" {
  name       = "main-db-subnet-group1"
  subnet_ids = var.subnet_ids
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_db_instance" "main-rds" {
  instance_class = "db.t4g.micro"
  identifier     = var.rds_identifier
  engine         = "postgres"
  engine_version = "17"

  allocated_storage = 20
  db_name           = "financeiro"
  username          = "portal"
  password          = random_password.db_password.result
  apply_immediately = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [var.sg_id]

  publicly_accessible = false
  skip_final_snapshot = true
}
