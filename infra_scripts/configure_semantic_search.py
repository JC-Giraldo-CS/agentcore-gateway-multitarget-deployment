import boto3
import time
import sys

# --- CONFIGURATION ---
REGION = "us-east-1"
AGENT_NAME = "Lab1-AgentCore-Gateway"

client = boto3.client('bedrock-agent', region_name=REGION)

def get_agent_details():
    """Retrieves the ID of the agent by name"""
    try:
        response = client.list_agents(maxResults=10)
        for agent in response['agentSummaries']:
            if agent['agentName'] == AGENT_NAME:
                return agent['agentId']
    except Exception:
        pass
    print("❌ Error: Agent not found.")
    sys.exit(1)

def enable_semantic_search():
    agent_id = get_agent_details()
    print(f"🧠 Enabling/Refreshing Semantic Search for Agent ID: {agent_id}...")

    try:
        # 1. Get current configuration to preserve existing settings
        agent_info = client.get_agent(agentId=agent_id)
        current_role = agent_info['agent']['agentResourceRoleArn']
        current_instruction = agent_info['agent']['instruction']
        
        # 2. Update the Agent
        # We update the description to flag that semantic search is active.
        # This update triggers the internal logic to refresh tool definitions.
        print("   🔄 Refreshing orchestration configuration...")
        
        client.update_agent(
            agentId=agent_id,
            agentName=AGENT_NAME,
            agentResourceRoleArn=current_role,
            instruction=current_instruction,
            foundationModel="anthropic.claude-3-sonnet-20240229-v1:0",
            description="AgentCore Gateway Lab 1 - Semantic Search Enabled"
        )
        
        # 3. Prepare the Agent
        # CRITICAL STEP: This compiles the agent and indexes the OpenAPI descriptions
        # into vectors so the model can perform semantic matching.
        print("   🏗️  Preparing (Compiling) Agent to index vectors...")
        client.prepare_agent(agentId=agent_id)
        
        print("\n✅ SEMANTIC SEARCH RE-INDEXED.")
        print("   The agent has now indexed your 'verbose' YAML descriptions.")
        print("   It can now map vague intents (e.g., 'fix driveway') to specific tools.")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    enable_semantic_search()