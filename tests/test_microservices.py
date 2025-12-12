import boto3
import requests
import json
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SECRET_ARN = os.getenv("AGENT_SECRET_ARN")
API_URL = os.getenv("AGENT_API_URL")

if not SECRET_ARN or not API_URL:
    print("❌ ERROR: Missing environment variables in .env")
    sys.exit(1)

def get_agent_credentials():
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId=SECRET_ARN)
    return json.loads(response['SecretString'])

def get_multiscope_token(creds):
    print(f"🔄 Authenticating for Microservices Access...")
    auth = (creds['ClientId'], creds['ClientSecret'])
    
    # REQUESTING MULTIPLE SCOPES: We need access to both tools
    data = {
        'grant_type': 'client_credentials',
        'scope': 'tools/invoice_generator tools/schedule_optimizer' 
    }
    
    response = requests.post(creds['TokenUrl'], auth=auth, data=data)
    
    if response.status_code == 200:
        print("✅ Multi-scope JWT Token received.")
        return response.json()['access_token']
    else:
        print(f"❌ Auth Failed: {response.text}")
        sys.exit(1)

def test_invoice_generator(token):
    print("\n--- TEST 1: INVOICE GENERATOR (Write) ---")
    endpoint = f"{API_URL}/invoice"
    
    payload = {
        "project_id": "PROJ-101",
        "customer_id": "CUST-500",
        "total_amount": 4500.50,
        "details": {"labor": 2000, "materials": 2500.50}
    }
    
    headers = {'Authorization': token, 'Content-Type': 'application/json'}
    response = requests.post(endpoint, headers=headers, json=payload)
    
    if response.status_code == 201:
        data = response.json()
        print(f"✅ Invoice Created: {data['invoice_id']}")
        print(f"   Status: {data['status']}")
    else:
        print(f"❌ Failed to create invoice. Status: {response.status_code}")
        print(response.text)

def test_schedule_optimizer(token):
    print("\n--- TEST 2: SCHEDULE OPTIMIZER (Read Complex) ---")
    endpoint = f"{API_URL}/schedule"
    headers = {'Authorization': token, 'Content-Type': 'application/json'}

    # CASE A: SUCCESS (Available Crew + Available Equipment)
    # Based on our seed data: CREW_ALPHA (Available) + EXCAVATOR_01 (Available)
    payload_success = {
        "date": "2023-11-20",
        "crew_id": "CREW_ALPHA", 
        "equipment_id": "EXCAVATOR_01"
    }
    
    print("👉 Scenario A: Testing Valid Resources...")
    resp_a = requests.post(endpoint, headers=headers, json=payload_success)
    data_a = resp_a.json()
    
    if data_a.get('scheduling_status') == 'CONFIRMED':
        print(f"✅ Scenario A Passed: Status is {data_a['scheduling_status']}")
    else:
        print(f"❌ Scenario A Failed: {data_a}")

    # CASE B: CONFLICT (Busy Crew)
    # Based on our seed data: CREW_BETA is 'BUSY'
    payload_conflict = {
        "date": "2023-11-20",
        "crew_id": "CREW_BETA",
        "equipment_id": "EXCAVATOR_01"
    }
    
    print("👉 Scenario B: Testing Conflict Resources...")
    resp_b = requests.post(endpoint, headers=headers, json=payload_conflict)
    data_b = resp_b.json()
    
    if data_b.get('scheduling_status') == 'CONFLICT':
        print(f"✅ Scenario B Passed: Detected CONFLICT correctly.")
        print(f"   Details: Crew Status is {data_b['resources']['crew']['status']}")
    else:
        print(f"❌ Scenario B Failed: {data_b}")

if __name__ == "__main__":
    creds = get_agent_credentials()
    token = get_multiscope_token(creds)
    
    test_invoice_generator(token)
    test_schedule_optimizer(token)