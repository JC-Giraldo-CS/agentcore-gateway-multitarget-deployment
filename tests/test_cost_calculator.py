import boto3
import requests
import json
import sys
import os

from dotenv import load_dotenv # <--- NUEVA IMPORTACIÓN

# 1. Cargar variables del archivo .env
load_dotenv()

# ==========================================
# CONFIGURATION (Replace with your Output values)
SECRET_ARN = os.getenv("AGENT_SECRET_ARN")
API_URL = os.getenv("AGENT_API_URL")

# Validación defensiva: Si no existen, avisar al desarrollador
if not SECRET_ARN or not API_URL:
    print("❌ ERROR: Faltan variables de entorno.")
    print("   Asegúrate de crear el archivo .env con AGENT_SECRET_ARN y AGENT_API_URL")
    sys.exit(1)

def get_agent_credentials():
    print(f"🔐 Fetching credentials from Secrets Manager...")
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId=SECRET_ARN)
    return json.loads(response['SecretString'])

def get_oauth_token(creds):
    print(f"🔄 Authenticating with Cognito...")
    auth = (creds['ClientId'], creds['ClientSecret'])
    
    # We specifically ask for the 'cost_calculator' scope now
    data = {
        'grant_type': 'client_credentials',
        'scope': 'tools/cost_calculator' 
    }
    
    response = requests.post(creds['TokenUrl'], auth=auth, data=data)
    
    if response.status_code == 200:
        print("✅ JWT Token received.")
        return response.json()['access_token']
    else:
        print(f"❌ Auth Failed: {response.text}")
        sys.exit(1)

def test_calculator():
    print("\n--- TEST: COST CALCULATOR LAMBDA ---\n")

    # 1. Get Token
    creds = get_agent_credentials()
    token = get_oauth_token(creds)

    # 2. Define the payload (The construction project)
    payload = {
        "project_size_sqft": 1500,
        "labor_hours": 40,
        "materials_list": ["CEMENT", "WOOD", "BRICKS", "NON_EXISTENT_ITEM"]
    }

    # 3. Call the API
    endpoint = f"{API_URL}/cost-calculator"
    print(f"🚀 Invoking: {endpoint}")
    headers = {
        'Authorization': token,
        'Content-Type': 'application/json'
    }
    
    response = requests.post(endpoint, headers=headers, json=payload)
    
    # 4. Analyze Result
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success! Total Cost: ${data['total_cost']}")
        print("📝 Breakdown:")
        print(json.dumps(data['breakdown'], indent=2))
        
        # Simple verification
        if data['total_cost'] > 0 and len(data['breakdown']['line_items']) == 4:
            print("\n🎉 INTEGRATION TEST PASSED")
        else:
            print("\n⚠️ Logic Warning: Check calculations.")
    else:
        print(f"❌ Failed. Status: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    test_calculator()