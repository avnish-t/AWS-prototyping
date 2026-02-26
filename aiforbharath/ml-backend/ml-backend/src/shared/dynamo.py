import boto3
from boto3.dynamodb.conditions import Key

_ddb = None

def ddb():
    global _ddb
    if _ddb is None:
        _ddb = boto3.resource("dynamodb")
    return _ddb

def table(name: str):
    return ddb().Table(name)

def put_item(table_name: str, item: dict):
    table(table_name).put_item(Item=item)

def get_item(table_name: str, key: dict) -> dict | None:
    r = table(table_name).get_item(Key=key)
    return r.get("Item")

def update_item(table_name: str, key: dict, update_expr: str, expr_vals: dict, expr_names: dict | None = None) -> dict:
    params = {
        "Key": key,
        "UpdateExpression": update_expr,
        "ExpressionAttributeValues": expr_vals,
        "ReturnValues": "ALL_NEW"
    }
    if expr_names:
        params["ExpressionAttributeNames"] = expr_names
    return table(table_name).update_item(**params)["Attributes"]

def query_chunks_by_document(chunks_table: str, document_id: str) -> list[dict]:
    r = table(chunks_table).query(KeyConditionExpression=Key("document_id").eq(document_id))
    return r.get("Items", [])