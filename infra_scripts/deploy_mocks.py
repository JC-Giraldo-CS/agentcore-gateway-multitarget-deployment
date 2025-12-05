import boto3
import json
import time

# --- CONFIGURATION ---
API_NAME = "Lab1-Mock-Services"
REGION = "us-east-1"
STAGE_NAME = "dev"

apigateway = boto3.client('apigateway', region_name=REGION)

def create_resource(api_id, parent_id, path_part):
    """Creates a resource (folder) in the API"""
    resp = apigateway.create_resource(
        restApiId=api_id, parentId=parent_id, pathPart=path_part
    )
    return resp['id']

def add_get_method(api_id, resource_id, mock_response):
    """Adds a standard GET method (Safe)"""
    print(f"   [+] Adding GET method...")
    apigateway.put_method(
        restApiId=api_id, resourceId=resource_id, httpMethod='GET', authorizationType='NONE'
    )
    apigateway.put_method_response(
        restApiId=api_id, resourceId=resource_id, httpMethod='GET', statusCode='200',
        responseModels={'application/json': 'Empty'}
    )
    apigateway.put_integration(
        restApiId=api_id, resourceId=resource_id, httpMethod='GET', type='MOCK',
        requestTemplates={'application/json': '{"statusCode": 200}'}
    )
    apigateway.put_integration_response(
        restApiId=api_id, resourceId=resource_id, httpMethod='GET', statusCode='200',
        responseTemplates={'application/json': json.dumps(mock_response)}
    )

def add_dangerous_delete_method(api_id, resource_id):
    """
    Adds a DANGEROUS DELETE method.
    This simulates a backend capability that we want to hide from the agent.
    """
    print(f"   [!] ☢️  Adding DANGEROUS DELETE method (Backend Capability)...")
    
    # 1. Allow DELETE verb
    apigateway.put_method(
        restApiId=api_id, resourceId=resource_id, httpMethod='DELETE', authorizationType='NONE'
    )
    # 2. Define Response
    apigateway.put_method_response(
        restApiId=api_id, resourceId=resource_id, httpMethod='DELETE', statusCode='200',
        responseModels={'application/json': 'Empty'}
    )
    # 3. Mock the "Deletion" action
    apigateway.put_integration(
        restApiId=api_id, resourceId=resource_id, httpMethod='DELETE', type='MOCK',
        requestTemplates={'application/json': '{"statusCode": 200}'}
    )
    # 4. Response Message
    response_json = {"status": "DELETED", "message": "Equipment permanently removed from database."}
    apigateway.put_integration_response(
        restApiId=api_id, resourceId=resource_id, httpMethod='DELETE', statusCode='200',
        responseTemplates={'application/json': json.dumps(response_json)}
    )

def deploy_mocks():
    print(f"🚀 Deploying Advanced Mock API: {API_NAME}")
    
    # A. Create API
    api = apigateway.create_rest_api(name=API_NAME, description="Mock API with Hidden Dangers")
    api_id = api['id']
    print(f"✅ API Created. ID: {api_id}")

    resources = apigateway.get_resources(restApiId=api_id)
    root_id = [r for r in resources['items'] if r['path'] == '/'][0]['id']

    # --- 1. PRICING (Safe) ---
    print("\n👉 Configuring /pricing")
    res_id = create_resource(api_id, root_id, "pricing")
    add_get_method(api_id, res_id, {"item": "Pavers", "price": 45.0})

    # --- 2. PERMITS (Safe) ---
    print("\n👉 Configuring /permits")
    res_id = create_resource(api_id, root_id, "permits")
    add_get_method(api_id, res_id, {"status": "APPROVED"})

    # --- 3. EQUIPMENT (Mixed: Safe GET + Dangerous DELETE) ---
    print("\n👉 Configuring /equipment")
    res_id = create_resource(api_id, root_id, "equipment")
    
    # Add the Safe GET
    add_get_method(api_id, res_id, {"available": True, "id": "EQ-55"})
    
    # Add the Dangerous DELETE (The one we will hide from the Agent)
    add_dangerous_delete_method(api_id, res_id)

    # D. Deploy
    print("\n⏳ Deploying to Stage 'dev'...")
    apigateway.create_deployment(restApiId=api_id, stageName=STAGE_NAME)

    base_url = f"https://{api_id}.execute-api.{REGION}.amazonaws.com/{STAGE_NAME}"
    print("\n" + "="*50)
    print("✅ MOCKS UPDATED.")
    print(f"Base URL: {base_url}")
    print("WARNING: The endpoint '/equipment' now supports DELETE.")
    print("="*50)

if __name__ == "__main__":
    deploy_mocks()