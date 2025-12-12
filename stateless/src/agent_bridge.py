import json
import boto3
import os
import logging

# Configure Logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

lambda_client = boto3.client('lambda')

def lambda_handler(event, context):
    """
    Agent Bridge (Dispatcher) - V2
    Routes requests from Amazon Bedrock Agent to specific Lambda microservices.
    Supports both 'parameters' (GET style) and 'requestBody' (POST style) inputs.
    """
    logger.info(f"Bedrock Event Received: {json.dumps(event)}")

    # 1. Extract context from Bedrock event
    agent = event.get('agent', {})
    actionGroup = event.get('actionGroup', '')
    apiPath = event.get('apiPath', '')
    httpMethod = event.get('httpMethod', '')
    
    # --- ENHANCED PARSING LOGIC ---
    body_payload = {}
    
    # A. Check 'parameters' list (Standard for GET or simple inputs)
    parameters = event.get('parameters', [])
    for param in parameters:
        val = param['value']
        # Try to convert numbers if type is specified
        if param.get('type') == 'number':
            try: val = float(val)
            except: pass
        body_payload[param['name']] = val

    # B. Check 'requestBody' (Standard for POST with JSON body in OpenAPI)
    # Structure: requestBody -> content -> application/json -> properties
    req_body = event.get('requestBody', {})
    content = req_body.get('content', {})
    app_json = content.get('application/json', {})
    properties = app_json.get('properties', [])
    
    for prop in properties:
        name = prop['name']
        val = prop['value']
        # Bedrock sends almost everything as string in 'value', try converting if type is number
        if prop.get('type') == 'number':
            try: val = float(val)
            except: pass
        body_payload[name] = val
        
    logger.info(f"Extracted Payload: {json.dumps(body_payload)}")

    # 2. Routing Logic (Map Paths to Functions)
    target_function = None
    
    if apiPath == '/cost-calculator':
        target_function = os.environ.get('COST_FUNC_NAME')
    elif apiPath == '/invoice':
        target_function = os.environ.get('INVOICE_FUNC_NAME')
    elif apiPath == '/schedule':
        target_function = os.environ.get('SCHEDULE_FUNC_NAME')
    elif apiPath in ['/incidents', '/daily-logs']:
        # Zevbit Mock handles both, we inject the 'action' based on the path
        target_function = os.environ.get('ZEVBIT_FUNC_NAME')
        if apiPath == '/incidents':
            body_payload['action'] = 'create_incident_report'
        elif apiPath == '/daily-logs':
            body_payload['action'] = 'get_daily_log'
    
    # If no route matches
    if not target_function:
        error_msg = f"Path {apiPath} is not implemented in the Bridge."
        logger.error(error_msg)
        return build_bedrock_response(actionGroup, apiPath, 404, {"error": error_msg})

    # 3. Invocation Logic
    try:
        # Wrap the payload to simulate an API Gateway event for downstream Lambdas
        invocation_payload = {
            "body": json.dumps(body_payload), 
            "httpMethod": httpMethod,
            "path": apiPath
        }
        
        logger.info(f"Invoking Function: {target_function}")
        
        response = lambda_client.invoke(
            FunctionName=target_function,
            InvocationType='RequestResponse',
            Payload=json.dumps(invocation_payload)
        )
        
        # Read the response stream
        response_payload = json.loads(response['Payload'].read())
        
        # Extract body from the downstream Lambda response
        # (Assuming downstream returns { statusCode: 200, body: "..." })
        final_body = json.loads(response_payload.get('body', '{}'))
        status_code = response_payload.get('statusCode', 200)

        logger.info(f"Downstream Response: {status_code}")

        return build_bedrock_response(actionGroup, apiPath, status_code, final_body)

    except Exception as e:
        logger.error(f"Error invoking downstream function: {str(e)}")
        return build_bedrock_response(actionGroup, apiPath, 500, {"error": str(e)})

def build_bedrock_response(actionGroup, apiPath, httpCode, responseBody):
    """
    Formats the response according to Amazon Bedrock Agent requirements.
    """
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": actionGroup,
            "apiPath": apiPath,
            "httpMethod": "POST",
            "httpStatusCode": httpCode,
            "responseBody": {
                "application/json": {
                    "body": json.dumps(responseBody)
                }
            }
        }
    }