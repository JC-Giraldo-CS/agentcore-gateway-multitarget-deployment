import json
import logging
import random
from datetime import datetime

# Setup logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    Mock Handler for Zevbit Construction ERP.
    Handles 'create_incident_report' and 'get_daily_log'.
    """
    logger.info(f"Received event: {json.dumps(event)}")
    
    # 1. Determine the path/action (Simplifying for direct Agent invocation or API Proxy)
    # Bedrock Agents usually send the function name in specific fields, 
    # but for this mock we will look for an 'action' parameter in the body or route key.
    
    # Parsing body if it comes from API Gateway
    body = {}
    if 'body' in event:
        try:
            body = json.loads(event['body']) if isinstance(event['body'], str) else event['body']
        except:
            pass
            
    # Fallback: Check if 'action' is directly in the event (Direct Lambda invoke)
    action = body.get('action') or event.get('action')
    
    # 2. Router Logic
    if action == 'create_incident_report':
        return handle_create_incident(body)
    elif action == 'get_daily_log':
        return handle_get_daily_log(body)
    else:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": f"Unknown action: {action}. Supported: create_incident_report, get_daily_log"})
        }

def handle_create_incident(payload):
    """Simulates creating a safety incident in Zevbit"""
    description = payload.get('description', 'No description provided')
    severity = payload.get('severity', 'medium')
    
    # Simulate processing logic
    incident_id = f"INC-{random.randint(1000, 9999)}"
    
    response = {
        "status": "success",
        "data": {
            "incident_id": incident_id,
            "status": "OPEN",
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
            "message": f"Incident reported successfully: {description[:50]}..."
        }
    }
    
    return {
        "statusCode": 201,
        "headers": { "Content-Type": "application/json" },
        "body": json.dumps(response)
    }

def handle_get_daily_log(payload):
    """Simulates retrieving logs for a site"""
    project_id = payload.get('project_id', '101')
    date = payload.get('date', datetime.now().strftime("%Y-%m-%d"))
    
    # Mock Data Generation
    mock_logs = [
        {"time": "08:00", "activity": "Crew arrival and safety briefing", "weather": "Sunny"},
        {"time": "10:30", "activity": "Foundation pouring started", "material": "Concrete Type-B"},
        {"time": "13:00", "activity": "Lunch break", "notes": "All crew accounted for"},
        {"time": "15:45", "activity": "Excavator maintenance issue reported", "equipment": "CAT-320"}
    ]
    
    response = {
        "status": "success",
        "data": {
            "project_id": project_id,
            "date": date,
            "supervisor": "John Doe",
            "entries": mock_logs
        }
    }
    
    return {
        "statusCode": 200,
        "headers": { "Content-Type": "application/json" },
        "body": json.dumps(response)
    }