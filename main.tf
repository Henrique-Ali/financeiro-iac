# Descomente esse bloco para utilizar o remote state ao invés do local state!
/*
terraform {
  backend "s3" {
    bucket         = "terraform-rs-financeiro-ti"
    key            = "financeiro/terraform.tfstate"
    region         = "sa-east-1"
    dynamodb_table = "terraform-state-locking"
    profile        = "terraform-ti"
    encrypt        = true
  }
}
*/


provider "aws" {
  region  = "sa-east-1"
  profile = "terraform-ti"
}

locals {
  lambdas = toset([
    for r in var.lambdas_names : r.lambda
  ])
}

locals {
  routes = {
    for r in var.lambdas_names : r.lambda => "${r.method} ${r.path}"...
  }
}

module "network" {
  source = "./modules/network"
}

module "lambda_shared" {
  source      = "./modules/lambda_shared"
  secrets_arn = module.rds.secrets_arn
  secret_key  = var.secret_key
}

module "lambdas_functions" {
  source                = "./modules/lambda_function"
  for_each              = local.lambdas
  name                  = each.key
  sg_id                 = module.network.lambda_sg_id
  subnet_ids            = module.network.private_subnets
  api_arn               = module.api_gateway_shared.api_arn
  create_api_permission = true
  lambda_iam_arn        = module.lambda_shared.lambda_iam_arn
  layers_arn            = module.lambda_shared.layers_arn
  env_variables = {
    DB_HOST = module.rds.rds_hostname
  }
}

module "lambda_query" {
  source         = "./modules/lambda_function"
  name           = "financeiro-query"
  sg_id          = module.network.lambda_sg_id
  subnet_ids     = module.network.private_subnets
  lambda_iam_arn = module.lambda_shared.lambda_iam_arn
  layers_arn     = module.lambda_shared.layers_arn
  env_variables = {
    DB_HOST = module.rds.rds_hostname
  }
}

module "api_gateway_shared" {
  source = "./modules/apigateway_shared"
}

module "api_gateway" {
  source            = "./modules/apigateway_route"
  for_each          = local.routes
  lambda_invoke_arn = module.lambdas_functions[each.key].lambda_invoke_arns
  gateway_id        = module.api_gateway_shared.api_id
  route             = each.value
}

module "rds" {
  source         = "./modules/rds"
  rds_identifier = "financeiro-db"
  sg_id          = module.network.rds_sg_id
  subnet_ids     = module.network.private_subnets
}

resource "aws_lambda_invocation" "setup_db" {
  function_name = module.lambda_function["financeiro-query"].lambda_name
  input = jsonencode({
    tipo = 0
  })
  depends_on = [module.rds, module.lambda_function]
}

module "amplify" {
  source           = "./modules/amplify"
  api_endpoint     = module.api_gateway_shared.api_endpoint
  repository_front = "https://github.com/Henrique-Ali-Portal/financeiro"
  token            = var.github_token
}
