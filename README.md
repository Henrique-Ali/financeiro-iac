# 🚀 Projeto Financeiro com Terraform na AWS

Desenvolvi esse projeto com o objetivo de estudar, na prática, Infraestrutura como Código (IaC) utilizando Terraform na AWS.

Ao longo do processo, foquei em estruturação, reutilização de código e principalmente no gerenciamento de estado, trabalhando a ideia de conseguir reproduzir a mesma infraestrutura em diferentes cenários.

---

## 🏗️ Arquitetura

A aplicação segue um modelo serverless, com os serviços rodando dentro de uma VPC e com comunicação controlada entre eles.

![Arquitetura do Projeto](Diagrama%20Projeto.png)

---

## 📌 Projeto

A ideia foi manter tudo o mais isolado possível, evitando exposição desnecessária à internet.

### API Gateway
- Recebe as requisições
- Direciona para as funções da aplicação

### AWS Lambda
- Responsável pela lógica
- Executa dentro da VPC

### RDS PostgreSQL
- Banco de dados da aplicação
- Fica em subnet privada, sem acesso externo

### Secrets Manager
- Armazena credenciais
- Evita deixar informações sensíveis no código

### VPC e subnets privadas
- Comunicação interna entre serviços

### VPC Endpoint
- Permite acesso ao Secrets Manager sem internet

### Security Groups
- Controlam o tráfego
- Apenas o necessário é liberado

---

## 🎯 Sobre o Frontend

Pra conseguir focar mais na parte de infraestrutura, o frontend não foi o foco desse projeto.

Ele foi gerado com ajuda de IA (Google Gemini) e está em um repositório separado: [Financeiro-Web](https://github.com/Henrique-Ali/financeiro-web)

---

## 🚀 Como executar

Antes de começar, caso seja a primeira vez utilizando o AWS Amplify, é necessário acessar o console da AWS para conectar sua conta ao GitHub e conceder as permissões necessárias.

### 1. Bootstrap

```bash
cd bootstrap
terraform init
terraform apply
```

### 2. Configurar backend

Editar o `main.tf` na raiz com os dados do S3 e DynamoDB

### 3. Subir infraestrutura

```bash
terraform init
terraform apply
```

---

Henrique Ali — [LinkedIn](https://www.linkedin.com/in/henrique-ali/)