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

def find_categories(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, name, monthly_limit FROM categories WHERE user_id = %s AND active = %s;
        """

        cursor.execute(
            query, (id, True,)
        )

        rows = cursor.fetchall()

        print(rows)

        if not rows:
            return {"error": "Nenhum linha encontrada"}

        data = []
        for row in rows:
            data.append({"id": row[0], "name": row[1], "monthlyLimit": row[2]})

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

def create_categories(id, name, monthlyLimit):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        INSERT INTO categories (user_id, name, monthly_limit) VALUES (%s, %s, %s) RETURNING id, name, monthly_limit;
    """

    cursor.execute(
        query, (id, name, monthlyLimit,)
    )

    resp = cursor.fetchone()

    conn.commit()
    cursor.close()
    conn.close()

    return resp

def detele_categories(user_id, cat_id):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        UPDATE categories SET active = %s WHERE user_id = %s AND id = %s;
    """

    cursor.execute(
        query, (False, user_id, cat_id,)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return { "message": "Categoria removida com sucesso" }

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
        
        if method == "GET" and path == "/categories":
            category = find_categories(id)
            return response(category["status_code"], category["body"])

        if method == "POST" and path == "/categories":
            body = json.loads(event["body"])
            category = create_categories(id, body["name"], body["monthlyLimit"])
            return response(200, category)
        
        if method == "DELETE" and path == "/categories":
            category_id = event["queryStringParameters"]["id"] or {}
            resp = detele_categories(id, category_id)
            return response(200, resp)
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})