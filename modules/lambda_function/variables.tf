variable "name" {
  type = string
}

variable "sg_id" {
  type = string
}

variable "api_arn" {
  type    = string
  default = null
}

variable "create_api_permission" {
  type    = bool
  default = false
}

variable "subnet_ids" {
  type = list(string)
}

variable "lambda_iam_arn" {
  type = string
}

variable "layers_arn" {
  type = string
}

variable "env_variables" {
  type    = map(string)
  default = {}
}
