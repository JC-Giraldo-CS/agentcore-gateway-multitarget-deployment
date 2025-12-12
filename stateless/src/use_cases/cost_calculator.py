import json
import boto3
import os
import sys
from decimal import Decimal

# --- PATH HACK FOR SAM LAYOUT ---
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from src.shared.resilience import cached_handler

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('PRICING_TABLE_NAME')

@cached_handler(prefix="COST", ttl_seconds=60)
def lambda_handler(event, context):
    print(f"💰 Cost Calculator invoked. Event: {json.dumps(event)}")
    
    # 1. Parse Input
    try:
        if 'body' in event and event['body']:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        else:
            body = event
    except Exception as e:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid JSON"})}

    # 2. Setup Variables
    table = dynamodb.Table(TABLE_NAME)
    material_cost = 0.0
    details = []
    
    # --- LOGIC BRANCHING ---
    
    # SCENARIO A: Agent Request (Single material with quantity)
    if 'material_id' in body:
        m_id = body['material_id']
        qty = float(body.get('quantity', 1))
        print(f"🤖 Agent Request: {m_id} x {qty}")
        
        try:
            response = table.get_item(Key={'material_id': m_id})
            if 'Item' in response:
                price = float(response['Item']['price'])
                cost = price * qty
                material_cost += cost
                details.append({
                    "item": response['Item'].get('name', m_id),
                    "unit_price": price,
                    "quantity": qty,
                    "total": cost,
                    "status": "found"
                })
            else:
                print(f"⚠️ Material {m_id} not found in DB")
                details.append({"item": m_id, "status": "not_found"})
        except Exception as e:
            print(f"❌ DB Error: {e}")

    # SCENARIO B: Legacy Lab 2 Request (List of materials, quantity 1 implied)
    else:
        materials_list = body.get('materials_list', [])
        print(f"📜 Legacy Request: {materials_list}")
        
        for item_id in materials_list:
            try:
                response = table.get_item(Key={'material_id': item_id})
                if 'Item' in response:
                    price = float(response['Item']['price'])
                    material_cost += price
                    details.append({
                        "item": response['Item'].get('name', item_id),
                        "price": price,
                        "status": "found"
                    })
                else:
                    details.append({"item": item_id, "price": 0, "status": "not_found"})
            except Exception as e:
                print(f"❌ DB Error: {e}")

    # 3. Final Calculation
    labor_hours = float(body.get('labor_hours', 0))
    labor_cost = labor_hours * 50.0
    total_cost = labor_cost + material_cost

    result = {
        "total_cost": total_cost,
        "currency": "USD",
        "breakdown": {
            "labor_cost": labor_cost,
            "material_cost": material_cost,
            "line_items": details
        }
    }
    
    return {
        "statusCode": 200,
        "headers": { "Content-Type": "application/json" },
        "body": json.dumps(result)
    }