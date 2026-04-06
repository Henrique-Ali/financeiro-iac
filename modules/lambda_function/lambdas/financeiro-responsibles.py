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

def find_responsibles(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, name, is_default FROM responsibles WHERE user_id = %s AND active = %s;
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
            data.append({"id": row[0], "name": row[1], "isDefault": row[2]})

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 404, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

def create_responsibles(id, name, isDefault):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO responsibles (user_id, name, is_default) VALUES (%s, %s, COALESCE(%s::boolean, %s)) RETURNING id, name, is_default;
        """

        cursor.execute(
            query, (id, name, isDefault, False)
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

def detele_responsibles(user_id, resp_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE responsibles SET active = %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (False, user_id, resp_id,)
        )

        conn.commit()

        return {"status_code": 200, "body": {"message": "Removido com sucesso!"}}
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
        
        if method == "GET" and path == "/responsibles":
            resp = find_responsibles(id)
            return response(resp["status_code"], resp["body"])

        if method == "POST" and path == "/responsibles":
            body = json.loads(event["body"])
            resp = create_responsibles(id, body["name"], body.get("isDefault") or None)
            return response(resp["status_code"], resp["body"])
        
        if method == "DELETE" and path == "/responsibles":
            responsible_id = event["queryStringParameters"]["id"] or {}
            resp = detele_responsibles(id, responsible_id)
            return response(resp["status_code"], resp["body"])
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})