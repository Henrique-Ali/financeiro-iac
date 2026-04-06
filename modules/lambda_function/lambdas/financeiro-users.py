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


def create_jwt(user):
    global SECRET_KEY

    if SECRET_KEY is None:
        SECRET_KEY = get_secret("financeiro/jwt/secret_key")

    payload = {
        "sub": str(user["id"]),
        "nome": user["nome"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token


def criar_usuario(nome, email, senha_hash):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        INSERT INTO users (nome, email, senha_hash)
        VALUES (%s, %s, %s)
        RETURNING id, nome, email, created_at
    """

    cursor.execute(query, (nome, email, senha_hash))
    usuario = cursor.fetchone()

    conn.commit()
    cursor.close()
    conn.close()

    usuario_formated = {
        "id": usuario[0],
        "nome": usuario[1],
        "email": usuario[2]
    }

    usuario_formated["token"] = create_jwt(usuario_formated)


    return usuario_formated


def buscar_usuario(identifier):

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT id, nome, email, created_at
        FROM users
        WHERE lower(nome) = lower(%s)
        or lower(email) = lower(%s)
        ORDER BY created_at DESC;
    """

    cursor.execute(
        query,
        (
            identifier,
            identifier,
        ),
    )
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    print(row)

    if not row:
        return None

    return row


def login(login, password):
    usuario = buscar_usuario(login)
    if not usuario:
        return {"status_code": 401, "body": {"erro": "Usuário ou senha não autoriazados!"}}

    id, nome, email, senha_hash = usuario

    if senha_hash != password:
        return {"status_code": 401, "body": {"erro": "Usuário ou senha não autoriazados!"}}

    token = create_jwt({"id": id, "nome": nome})

    return {"status_code": 200, "body": {"id": id, "nome": nome, "email": email, "token": token}}


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=str),
    }


def lambda_handler(event, context):

    method = event["requestContext"]["http"]["method"]
    path = event["rawPath"]

    try:

        if method == "POST" and path == "/auth/login":
            body = json.loads(event["body"])
            usuarios = login(body["login"], body["senha_hash"])
            return response(usuarios["status_code"], usuarios["body"])

        if method == "POST" and path == "/auth/register":
            body = json.loads(event["body"])
            usuario = criar_usuario(body["nome"], body["email"], body["senha_hash"])
            return response(201, usuario)
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})
