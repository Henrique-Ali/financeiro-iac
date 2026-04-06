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



def find_cards(id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            SELECT id, name, limit_amount, closing_day, due_day FROM cards WHERE user_id = %s AND active = %s;
        """

        cursor.execute(
            query, (id, True,)
        )

        rows = cursor.fetchall()

        print(rows)

        if not rows:
            return {"status_code": 200, "body": {"message": "Nenhum cartão encontrado"}}
        
        data = []
        for row in rows:
            data.append({"id": row[0], "name": row[1], "limit": row[2], "closingDay": row[3], "dueDay": row[4]})

        return {"status_code": 200, "body": data}
    except Exception as e:
        return {"status_code": 401, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    

def create_cards(id, name, limit, closingDay, dueDay):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO cards (user_id, name, limit_amount, closing_day, due_day) VALUES (%s, %s, %s, %s, %s) RETURNING id, name, limit_amount, closing_day, due_day;
        """

        cursor.execute(
            query, (id, name, limit, closingDay, dueDay)
        )

        resp = cursor.fetchone()

        conn.commit()
        cursor.close()
        conn.close()

        return {"status_code": 200, "body": resp}
    except Exception as e:
        return {"status_code": 404, "body": {"erro": str(e)}}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def pay_card_bill(id, cardId, month, year, accountId):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query1 = """
           SELECT closing_day FROM cards WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
        query1, (id, cardId,)
        )

        cardClousingDay = cursor.fetchone()

        if not cardClousingDay:
            return {"status_code": 404, "body": {"error": "Cartão não encontrado"}}
        
        cardClousingDay = cardClousingDay[0]

        initial_day = datetime(year, month, cardClousingDay)
        final_day = datetime(year, month+1, cardClousingDay)


        query2 = """
           SELECT id, amount FROM transactions WHERE user_id = %s AND date > %s AND date <= %s AND is_paid = %s AND card_id = %s;
        """
        cursor.execute(
        query2, (id, initial_day, final_day, False, cardId,)
        )

        transactions = cursor.fetchall()

        billSum = 0
        for t in transactions:
            billSum += t[1]
        

        query3 = """
            SELECT balance FROM accounts WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
        query3, (id, accountId,)
        )

        balance = cursor.fetchone()[0]

        if balance < billSum:
            return {"status_code": 200, "body": {"message": "Saldo insulficiente!"}}
        
        query4 = """
            UPDATE accounts SET balance = balance - %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
        query4, (billSum, id, accountId,)
        )
        conn.commit()

        query5 = """
           UPDATE transactions SET is_paid = %s, paid_at = %s WHERE user_id = %s AND date > %s AND date <= %s AND card_id = %s;
        """
        cursor.execute(
        query5, (True, datetime.now(), id, initial_day, final_day, cardId,)
        )
        conn.commit()

        return {"status_code": 200, "body": {"message": "Pago com sucesso!"}}

    except Exception as e:
        return {"status_code": 404, "body": str(e)}

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def detele_categories(user_id, card_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE cards SET active = %s WHERE user_id = %s AND id = %s;
        """

        cursor.execute(
            query, (False, user_id, card_id,)
        )

        conn.commit()

        return {"status_code": 200, "body": { "message": "Cartão removida com sucesso" }}
    except Exception as e:
        return {"status_code": 200, "body": { "error": str(e) }}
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
        
        if method == "GET" and path == "/cards":
            resp = find_cards(id)
            return response(resp["status_code"], resp["body"])

        if method == "POST" and path == "/cards":
            body = json.loads(event["body"])
            resp = create_cards(id, body["name"], body["limit"], body["closingDay"], body["dueDay"])
            return response(resp["status_code"], resp["body"])
        
        if method == "POST" and path == "/bills/pay":
            body = json.loads(event["body"])
            resp = pay_card_bill(id, body["cardId"], body["month"], body["year"], body["accountId"])
            return response(resp["status_code"], resp["body"])
        
        if method == "DELETE" and path == "/cards":
            card_id = event["queryStringParameters"]["id"] or None
            if not card_id:
                return response(404, {"error": "Id não encontrado"})
            resp = detele_categories(id, card_id)
            return response(resp["status_code"], resp["body"])
        
        return response(404, {"error": "rota não encontrada"})
    except Exception as e:
        return response(500, {"error": str(e)})