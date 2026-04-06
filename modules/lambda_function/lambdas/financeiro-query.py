import pg8000
import boto3
import os
import json
secrets_client = boto3.client("secretsmanager", region_name="sa-east-1")

def get_secret(secret_name):
    response = secrets_client.get_secret_value(SecretId=secret_name)
    return response['SecretString']


def criar_tabela():
    try:
        conn = pg8000.connect(
            host=os.getenv("DB_HOST"),
            port=5432,
            user="portal",
            password=get_secret("financeiro/db/password"),
            database="postgres",
            timeout=5
        )

        cursor = conn.cursor()
        cursor.execute("""
            CREATE EXTENSION IF NOT EXISTS "pgcrypto";

            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                nome TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS accounts (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                balance NUMERIC(14,2) NOT NULL DEFAULT 0,
                is_cash BOOLEAN NOT NULL DEFAULT FALSE,
                active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS cards (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                limit_amount NUMERIC(14,2) NOT NULL,
                closing_day SMALLINT NOT NULL CHECK (closing_day BETWEEN 1 AND 31),
                due_day SMALLINT NOT NULL CHECK (due_day BETWEEN 1 AND 31),
                active BOOLEAN NOT NULL DEFAULT TRUE,
                deleted_at TIMESTAMPTZ NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS categories (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                monthly_limit NUMERIC(14,2) NOT NULL DEFAULT 0,
                active BOOLEAN NOT NULL DEFAULT TRUE,
                deleted_at TIMESTAMPTZ NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS responsibles (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                active BOOLEAN NOT NULL DEFAULT TRUE,
                is_default BOOLEAN NOT NULL DEFAULT FALSE,
                deleted_at TIMESTAMPTZ NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS fixed_expenses (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                description TEXT NOT NULL,
                amount NUMERIC(14,2) NOT NULL,
                day SMALLINT NOT NULL CHECK (day BETWEEN 1 AND 31),
                active BOOLEAN NOT NULL DEFAULT TRUE,
                responsible_id UUID NULL REFERENCES responsibles(id),
                last_paid_date TIMESTAMPTZ NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                description TEXT NOT NULL,
                amount NUMERIC(14,2) NOT NULL,
                date TIMESTAMPTZ NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('INCOME', 'EXPENSE')),
                method TEXT NOT NULL CHECK (method IN ('CASH', 'CARD')),
                account_id UUID NULL REFERENCES accounts(id),
                card_id UUID NULL REFERENCES cards(id),
                installments INTEGER NULL CHECK (installments IS NULL OR installments >= 1),
                category_id UUID NULL REFERENCES categories(id),
                responsible_id UUID NULL REFERENCES responsibles(id),
                is_paid BOOLEAN NOT NULL DEFAULT FALSE,
                paid_at TIMESTAMPTZ NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );

            CREATE INDEX IF NOT EXISTS idx_accounts_user_id ON accounts(user_id);
            CREATE INDEX IF NOT EXISTS idx_cards_user_id ON cards(user_id);
            CREATE INDEX IF NOT EXISTS idx_categories_user_id ON categories(user_id);
            CREATE INDEX IF NOT EXISTS idx_fixed_expenses_user_id ON fixed_expenses(user_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
            CREATE INDEX IF NOT EXISTS idx_transactions_account_id ON transactions(account_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_card_id ON transactions(card_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_category_id ON transactions(category_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_responsible_id ON transactions(responsible_id);
        """
        )

        conn.commit()

        cursor.close()
        conn.close()

        return {
            "statusCode": 200,
            "body": f"Criado com sucesso!"
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": str(e)
        }

def consultar():
    try:
        conn = pg8000.connect(
            host=os.getenv("DB_HOST"),
            port=5432,
            user="portal",
            password=get_secret("financeiro/db/password"),
            database="postgres",
            timeout=5
        )

        cursor = conn.cursor()

        cursor.execute("""
            SELECT tablename 
            FROM pg_tables 
            WHERE schemaname = 'public';
        """)

        tabelas = cursor.fetchall()

        resultado = []

        for tabela in tabelas:
            nome_tabela = tabela[0]

            cursor.execute(f"SELECT COUNT(*) FROM {nome_tabela};")
            count = cursor.fetchone()[0]

            resultado.append({
                "tabela": nome_tabela,
                "registros": count
            })

        cursor.close()
        conn.close()

        return {
            "statusCode": 200,
            "body": resultado
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": str(e)
        }

def lambda_handler(event, context):
    if event["tipo"] == 0:
        return criar_tabela()
    return consultar()