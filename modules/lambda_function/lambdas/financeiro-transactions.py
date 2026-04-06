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

def add_account_amount(conn, cursor, user_id, account_id, amount):
    query = """
        UPDATE accounts SET balance = balance + %s WHERE user_id = %s AND id = %s;
    """

    cursor.execute(
        query, (amount, user_id, account_id,)
    )

    conn.commit()


def find_fixed_expenses(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id,
                description,
                amount,
                date,
                type,
                method,
                category_id,
                responsible_id,
                card_id,
                account_id,
                installments,
                is_paid
            FROM transactions WHERE user_id = %s;
        """

        cursor.execute(
            query, (id,)
        )

        rows = cursor.fetchall()

        print(rows)

        if not rows:
            return {"status_code": 200, "body": []}

        data = []
        for row in rows:
            data.append({
                "id": row[0],
                "description": row[1], 
                "amount": row[2], 
                "date": row[3].isoformat() if row[3] else None, 
                "type": row[4], 
                "method": row[5],
                "categoryId": row[6],
                "responsibleId": row[7],
                "cardId": row[8],
                "accountId": row[9],
                "installments": row[10],
                "isPaid": row[11]
            })

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

def create_transaction(
    user_id,
    description,
    amount,
    date,
    type,
    method,
    categoryId,
    responsibleId,
    cardId,
    accountId,
    installments,
    isPaid
):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO transactions (
                user_id,
                description,
                amount,
                date,
                type,
                method,
                category_id,
                responsible_id,
                card_id,
                account_id,
                installments,
                is_paid
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id,
                description,
                amount,
                date,
                type,
                method,
                category_id,
                responsible_id,
                card_id,
                account_id,
                installments,
                is_paid;
        """

        cursor.execute(query, (
            user_id,
            description,
            amount,
            date,
            type,
            method,
            categoryId,
            responsibleId,
            cardId,
            accountId,
            installments,
            isPaid
        ))

        resp = cursor.fetchone()

        conn.commit()

        if isPaid == True:
            add_account_amount(conn, cursor, user_id, accountId, amount * (-1 if type == "EXPENSE" else 1))

        transaction = {
            "id": resp[0],
            "description": resp[1], 
            "amount": resp[2], 
            "date": resp[3].isoformat() if resp[3] else None, 
            "type": resp[4], 
            "method": resp[5],
            "categoryId": resp[6],
            "responsibleId": resp[7],
            "cardId": resp[8],
            "accountId": resp[9],
            "installments": resp[10],
            "isPaid": resp[11]
        }

        return {"status_code": 200, "body": transaction}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def delete_transaction(id, transaction_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            DELETE FROM transactions WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (id, transaction_id,)
        )

        conn.commit()

        return {"status_code": 200, "body": {"menssage": "Deletetado com sucesso!"}}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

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
        
        if method == "GET" and path == "/transactions":
            resp = find_fixed_expenses(id)
            return response(resp["status_code"], resp["body"])

        if method == "POST" and path == "/transactions":
            body = json.loads(event["body"])
            print(body)
            resp = create_transaction(id, 
                                         body.get("description"), 
                                         body.get("amount"), 
                                         body.get("date"), 
                                         body.get("type"), 
                                         body.get("method"), 
                                         body.get("categoryId"),
                                         body.get("responsibleId"),
                                         body.get("cardId"),
                                         body.get("accountId"),
                                         body.get("installments"),
                                         body.get("isPaid"))
            return response(resp["status_code"], resp["body"])
        
        if method == "DELETE" and path == "/transactions":
            print("DELETE FOI")
            transaction_id = event["queryStringParameters"]["id"] or None
            if transaction_id == None:
                return response(404, {"error": "Sem dados"})
            resp = delete_transaction(id, transaction_id)
            return response(resp["status_code"], resp["body"])
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})