variable "github_token" {
  type      = string
  sensitive = true
}

variable "secret_key" {
  type      = string
  sensitive = true
}

variable "lambdas_names" {
  type = list(object({
    lambda = string
    method = string
    path   = string
  }))
  default = [{
    # Users
    lambda = "financeiro-users"
    method = "POST"
    path   = "/auth/login"
    },
    {
      lambda = "financeiro-users"
      method = "POST"
      path   = "/auth/register"
    },
    # Responsibles
    {
      lambda = "financeiro-responsibles"
      method = "GET"
      path   = "/responsibles"
    },
    {
      lambda = "financeiro-responsibles"
      method = "POST"
      path   = "/responsibles"
    },
    {
      lambda = "financeiro-responsibles"
      method = "DELETE"
      path   = "/responsibles"
    },
    # Categories
    {
      lambda = "financeiro-categories"
      method = "GET"
      path   = "/categories"
    },
    {
      lambda = "financeiro-categories"
      method = "POST"
      path   = "/categories"
    },
    {
      lambda = "financeiro-categories"
      method = "DELETE"
      path   = "/categories"
    },
    # Accounts
    {
      lambda = "financeiro-accounts"
      method = "GET"
      path   = "/accounts"
    },
    {
      lambda = "financeiro-accounts"
      method = "POST"
      path   = "/accounts"
    },
    {
      lambda = "financeiro-accounts"
      method = "DELETE"
      path   = "/accounts"
    },
    {
      lambda = "financeiro-accounts"
      method = "POST"
      path   = "/accounts/transfer"
    },
    # Cards
    {
      lambda = "financeiro-cards"
      method = "GET"
      path   = "/cards"
    },
    {
      lambda = "financeiro-cards"
      method = "POST"
      path   = "/cards"
    },
    {
      lambda = "financeiro-cards"
      method = "POST"
      path   = "/bills/pay"
    },
    {
      lambda = "financeiro-cards"
      method = "DELETE"
      path   = "/cards"
    },
    # Fixed Expenses
    {
      lambda = "financeiro-fixed-expenses"
      method = "GET"
      path   = "/fixed-expenses"
    },
    {
      lambda = "financeiro-fixed-expenses"
      method = "POST"
      path   = "/fixed-expenses"
    },
    {
      lambda = "financeiro-fixed-expenses"
      method = "POST"
      path   = "/fixed-expenses/pay"
    },
    {
      lambda = "financeiro-fixed-expenses"
      method = "DELETE"
      path   = "/fixed-expenses"
    },
    # Transactions
    {
      lambda = "financeiro-transactions"
      method = "GET"
      path   = "/transactions"
    },
    {
      lambda = "financeiro-transactions"
      method = "POST"
      path   = "/transactions"
    },
    {
      lambda = "financeiro-transactions"
      method = "DELETE"
      path   = "/transactions"
    }
  ]
}
