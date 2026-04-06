
variable "secret_key" {
  type = string
}

variable "secrets_arn" {
  type = string
}

variable "policies" {
  type = list(string)
  default = ["arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
  "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"]
}
