import boto3
import json
import time
import os
from botocore.exceptions import ClientError

# --- CONFIGURATION ---
CONFIG_FILE = "config/gateway_config.json"
OPENAPI_DIR = "openapi-specs"

SPEC_FILES = {
    "weather": "weather_api.yaml",
    "maps": "maps_api.yaml",
    "pricing": "supplier_pricing_api.yaml",
    "permits": "permit_status_api.yaml",
    "equipment": "equipment_rental_api.yaml"
}

def load_config():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def load_openapi_spec(target_name):
    filename = SPEC_FILES.get(target_name)
    if not filename:
        raise ValueError(f"No YAML file defined for {target_name}")
    file_path = os.path.join(OPENAPI_DIR, filename)
    print(f"   📖 Reading contract: {file_path}")
    with open(file_path, 'r') as f:
        return f.read()

def get_agent_id_by_name(client, agent_name):
    try:
        response = client.list_agents(maxResults=10)
        for agent in response['agentSummaries']:
            if agent['agentName'] == agent_name:
                return agent['agentId']
    except Exception:
        pass
    return None

def get_action_group_id(client, agent_id, ag_name):
    """Helper to find Action Group ID (required for updates)"""
    try:
        response = client.list_agent_action_groups(
            agentId=agent_id, agentVersion='DRAFT', maxResults=20
        )
        for ag in response['actionGroupSummaries']:
            if ag['actionGroupName'] == ag_name:
                return ag['actionGroupId']
    except Exception:
        pass
    return None

def deploy_agent_and_targets():
    config = load_config()
    region = config['region']
    agent_name = config['gateway_name']
    role_arn = config['roles']['execution_role_arn']
    
    print(f"🚀 Starting Deployment for: {agent_name}")
    client = boto3.client('bedrock-agent', region_name=region)

    # 1. Agent Logic
    agent_id = get_agent_id_by_name(client, agent_name)
    if not agent_id:
        print("   ✨ Creating new Agent...")
        # (Creation logic same as before...)
        # For brevity assuming agent exists as per Story 1
        return 
    else:
        print(f"   ℹ️  Using Agent ID: {agent_id}")

    # 2. Configure Targets
    print("\n🔗 Configuring Targets...")
    targets = config['targets']
    
    for target_name, target_info in targets.items():
        print(f"\n   [Target: {target_name.upper()}]")
        spec_content = load_openapi_spec(target_name)
        
        # Common Payload
        payload = {
            "agentId": agent_id,
            "agentVersion": "DRAFT",
            "actionGroupName": target_name,
            "actionGroupExecutor": {"customControl": "RETURN_CONTROL"},
            "apiSchema": {"payload": spec_content},
            "description": f"Integration for {target_name} API"
        }

        # Check if exists
        ag_id = get_action_group_id(client, agent_id, target_name)
        
        try:
            if ag_id:
                print(f"      🔄 Updating existing Action Group ({ag_id})...")
                # Update requires ID
                payload["actionGroupId"] = ag_id
                client.update_agent_action_group(**payload)
                print("      ✅ Update Complete.")
            else:
                print(f"      ✨ Creating new Action Group...")
                client.create_agent_action_group(**payload)
                print("      ✅ Creation Complete.")
                
        except Exception as e:
            print(f"      ❌ Error: {str(e)}")

    # 3. Prepare
    print("\n🏗️  Preparing Agent...")
    client.prepare_agent(agentId=agent_id)
    print("   ✅ Agent Prepared.")

if __name__ == "__main__":
    deploy_agent_and_targets()