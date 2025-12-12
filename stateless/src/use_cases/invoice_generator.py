import json
import boto3
import os
import uuid
import datetime
from decimal import Decimal

# We initialize the resource outside the handler
dynamodb = boto3.resource('dynamodb')
INVOICE_TABLE = os.environ.get('INVOICES_TABLE_NAME')

def sanitize_floats(data):
    """
    Recursively traverse a dictionary or list.
    If it finds a float, it converts it to Decimal.
    """
    if isinstance(data, float):
        return Decimal(str(data))
    if isinstance(data, dict):
        return {k: sanitize_floats(v) for k, v in data.items()}
    if isinstance(data, list):
        return [sanitize_floats(v) for v in data]
    return data

def lambda_handler(event, context):
    print(f"🧾 Invoice Generator invoked. Event: {json.dumps(event)}")
    
    try:
        # 1. Parse Input
        if 'body' in event and event['body']:
            body = json.loads(event['body'])
        else:
            body = event

        # Validation
        if 'project_id' not in body or 'total_amount' not in body:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Missing project_id or total_amount"})
            }

        # 2. Business Logic
        invoice_id = f"INV-{str(uuid.uuid4())[:8].upper()}"
        timestamp = datetime.datetime.now().isoformat()
        
        # Convert principal amount
        amount = Decimal(str(body['total_amount']))

        # --- CORRECTION HERE: Sanitize the ‘details’ object ---
        raw_details = body.get('details', {})
        safe_details = sanitize_floats(raw_details)

        invoice_item = {
            'invoice_id': invoice_id,
            'project_id': body['project_id'],
            'customer_id': body.get('customer_id', 'GUEST'),
            'amount': amount,
            'status': 'ISSUED',
            'created_at': timestamp,
            'details': safe_details # We use the safe version (without floats)
        }

        # 3. Persistence
        table = dynamodb.Table(INVOICE_TABLE)
        table.put_item(Item=invoice_item)
        print(f"✅ Invoice {invoice_id} saved successfully.")

        # 4. Response
        return {
            "statusCode": 201, 
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "message": "Invoice generated successfully",
                "invoice_id": invoice_id,
                "status": "ISSUED",
                "timestamp": timestamp
            })
        }

    except Exception as e:
        # We print the actual error in the CloudWatch logs for debugging purposes.
        print(f"❌ CRITICAL ERROR generating invoice: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "Internal Server Error"})
        }