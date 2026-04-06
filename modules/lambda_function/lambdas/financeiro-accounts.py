import json
import pg8000
import jwt
import boto3
import os
from datetime import datetime, timedelta, timezone

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": 5432,
    "user": "portal",
    "password": None,
    "database": "postgres",
}

SECRET_KEY = None

secrets_client = boto3.client("secretsmanager", region_name="sa-east-1")

def get_secret(secret_name):
    response = secrets_client.get_secret_value(SecretId=secret_name)
    return response['SecretString']


def get_connection():
    if DB_CONFIG["password"] is None:
        DB_CONFIG["password"] = get_secret("financeiro/db/password")

    return pg8000.connect(**DB_CONFIG, timeout=5)

def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=str),
    }

def decode_jwt(token):
    global SECRET_KEY
    try:
        if SECRET_KEY is None:
            SECRET_KEY = get_secret("financeiro/jwt/secret_key")
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token expirado")
    except jwt.InvalidTokenError:
        raise Exception("Token inválido")



def find_accounts(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, name, balance, is_cash FROM accounts WHERE user_id = %s AND active = %s;
        """

        cursor.execute(
            query, (id, True)
        )

        rows = cursor.fetchall()

        if not rows:
            return {"error": "Nenhum linha encontrada"}

        data = []
        for row in rows:
            data.append({"id": row[0], "name": row[1], "balance": row[2], "isCash": row[3]})

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def create_accounts(id, name, balance, isCash):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO accounts (user_id, name, balance, is_cash) VALUES (%s, %s, %s, %s) RETURNING id, name;
        """

        cursor.execute(
            query, (id, name, balance, isCash)
        )

        resp = cursor.fetchone()

        conn.commit()

        return {"status_code": 200, "body": resp}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def detele_accounts(user_id, account_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE accounts SET active = %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (False, user_id, account_id,)
        )

        conn.commit()

        return {"status_code": 200, "body": { "message": "Responsável removido com sucesso" }}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def find_account(user_id, id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, balance FROM accounts WHERE user_id = %s AND id = %s AND active = %s;
        """

        cursor.execute(
            query, (user_id, id, True)
        )

        row = cursor.fetchone()

        if not row:
            return None

        return {"status_code": 401, "body": {"id": row[0], "balance": row[1]}}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def change_balance(user_id, id, val):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE accounts SET balance = %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (val, user_id, id,)
        )

        conn.commit()

        return True
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def transfer_between_accounts(id, from_account, to_account, amount):
    data_from = find_account(id, from_account)
    data_to = find_account(id, to_account)


    if not data_from or not data_to:
        return {"error": "Conta não encontrada"}
    
    valor_from = data_from["balance"] - amount
    valor_to = data_to["balance"] + amount

    if valor_from < 0:
        return {"status": 422, "message": "Saldo insulficiente"}
    
    change_balance(id, from_account, valor_from)
    change_balance(id, to_account, valor_to)


    return {"status": 200, "message": "Tranferido com sucesso"}


def lambda_handler(event, context):

    auth = event.get("headers", {}).get("authorization")

    if not auth:
        return response(401, {"error": "Token não informado"})

    if not auth:
        return None

    if auth.startswith("Bearer "):
        auth = auth.split(" ")[1]

    
    payload = decode_jwt(auth)

    id = payload["sub"]

    method = event["requestContext"]["http"]["method"]
    path = event["rawPath"]

    try:
        
        if method == "GET" and path == "/accounts":
            account = find_accounts(id)
            return response(account["status_code"], account["body"])

        if method == "POST" and path == "/accounts":
            body = json.loads(event["body"])
            account = create_accounts(id, body["name"], body["balance"], body["isCash"])
            return response(account["status_code"], account["body"])
        
        if method == "POST" and path == "/accounts/transfer":
            body = json.loads(event["body"])
            account = transfer_between_accounts(id, body["fromAccountId"], body["toAccountId"], body["amount"])
            return response(account["status_code"], account["body"])
        
        if method == "DELETE" and path == "/accounts":
            account_id = event["queryStringParameters"]["id"] or {}
            resp = detele_accounts(id, account_id)
            return response(resp["status_code"], resp["body"])
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})