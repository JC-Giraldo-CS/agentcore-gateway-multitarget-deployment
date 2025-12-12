import json
import boto3
import os

# Initialize resources
dynamodb = boto3.resource('dynamodb')
CREW_TABLE = os.environ.get('CREW_TABLE_NAME')
EQUIPMENT_TABLE = os.environ.get('EQUIPMENT_TABLE_NAME')

def lambda_handler(event, context):
    print(f"📅 Schedule Optimizer invoked.")
    
    try:
        # 1. Parse Input
        if 'body' in event and event['body']:
            body = json.loads(event['body'])
        else:
            body = event
            
        requested_date = body.get('date')
        crew_id = body.get('crew_id')
        equipment_id = body.get('equipment_id')

        if not all([requested_date, crew_id, equipment_id]):
             return {"statusCode": 400, "body": json.dumps({"error": "Missing parameters"})}

        # 2. Check Availability (Parallel-ish logic)
        crew_table = dynamodb.Table(CREW_TABLE)
        eq_table = dynamodb.Table(EQUIPMENT_TABLE)

        # Query Crew
        crew_resp = crew_table.get_item(Key={'crew_id': crew_id})
        crew_status = 'UNKNOWN'
        if 'Item' in crew_resp:
            crew_status = crew_resp['Item'].get('status', 'UNAVAILABLE')
            
        # Query Equipment
        eq_resp = eq_table.get_item(Key={'equipment_id': equipment_id})
        eq_status = 'UNKNOWN'
        if 'Item' in eq_resp:
            eq_status = eq_resp['Item'].get('status', 'UNAVAILABLE')

        # 3. Business Decision
        is_available = (crew_status == 'AVAILABLE') and (eq_status == 'AVAILABLE')
        
        status_message = "CONFIRMED" if is_available else "CONFLICT"
        
        result = {
            "request_id": body.get('request_id', 'N/A'),
            "date": requested_date,
            "scheduling_status": status_message,
            "resources": {
                "crew": {"id": crew_id, "status": crew_status},
                "equipment": {"id": equipment_id, "status": eq_status}
            }
        }

        # 4. Response
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(result)
        }

    except Exception as e:
        print(f"❌ Error scheduling: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }