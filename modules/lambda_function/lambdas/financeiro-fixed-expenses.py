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

def find_fixed_expenses(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, description, amount, day, responsible_id, last_paid_date FROM fixed_expenses WHERE user_id = %s AND active = %s;
        """

        cursor.execute(
            query, (id, True,)
        )

        rows = cursor.fetchall()

        

        print(rows)

        if not rows:
            return {"status_code": 200, "body": []}

        data = []
        for row in rows:
            data.append({"id": row[0], "description": row[1], "amount": row[2], "day": row[3], "responsibleId": row[4], "lastPaidDate": row[5]})

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

def create_fixed_expenses(id, description, amount, day, responsibleId):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO fixed_expenses (user_id, description, amount, day, responsible_id) VALUES (%s, %s, %s, %s, %s) RETURNING id, description, amount, responsible_id, day;
        """

        cursor.execute(
            query, (id, description, amount, day, responsibleId)
        )

        resp = cursor.fetchone()
        conn.commit()

        return {"status_code": 200, "body": resp}
    except Exception as e:
        return {"status_code": 404, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def pay_fixed_expenses(id, expense_id, date_payment):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        print("Chamada foi")
        query = """
            UPDATE fixed_expenses SET last_paid_date = %s WHERE user_id = %s AND id = %s AND active = %s;
        """

        cursor.execute(
            query, (date_payment, id, expense_id, True)
        )

        conn.commit()
        print("Querry foi")

        return {"status_code": 200, "body": "Sucesso!"}
    except Exception as e:
        return {"status_code": 404, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    
def detele_expense(user_id, expense_id):

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE fixed_expenses SET active = %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (False, user_id, expense_id,)
        )

        conn.commit()

        return {"status_code": 200, "body": { "message": "Expense removida com sucesso" }}
    except Exception as e:
        return {"status_code": 404, "body": {"erro": str(e)}}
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
        
        if method == "GET" and path == "/fixed-expenses":
            expense = find_fixed_expenses(id)
            return response(expense["status_code"], expense["body"])

        if method == "POST" and path == "/fixed-expenses":
            body = json.loads(event["body"])
            expense = create_fixed_expenses(id, body["description"], body["amount"], body["day"], body["responsibleId"])
            return response(200, expense)
        
        if method == "POST" and path == "/fixed-expenses/pay":
            body = json.loads(event["body"])
            print(body)
            expense = pay_fixed_expenses(id, body["expenseId"], body["date"])
            return response(expense["status_code"], expense["body"])
        
        if method == "DELETE" and path == "/fixed-expenses":
            expense_id = event["queryStringParameters"]["id"] or None
            if not expense_id:
                return response(404, {"error": "Id não encontrado"})
            resp = detele_expense(id, expense_id)
            return response(resp["status_code"], resp["body"])
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})