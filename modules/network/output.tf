output "vpc_id" {
  value = aws_vpc.main_vpc.id
}

output "private_subnets" {
  value = [aws_subnet.sub_privada1.id, aws_subnet.sub_privada2.id]
}

output "lambda_sg_id" {
  value = aws_security_group.lambda_sg.id
}

output "rds_sg_id" {
  value = aws_security_group.rds_sg.id
}