import boto3
import sys

# --- CONFIGURATION ---
REGION = "us-east-1"
AGENT_NAME = "Lab1-AgentCore-Gateway"
ROLE_NAME = "Lab1-AgentGateway-ExecutionRole"

# Clients
bedrock_client = boto3.client('bedrock', region_name=REGION) 
bedrock_agent_client = boto3.client('bedrock-agent', region_name=REGION)
iam_client = boto3.client('iam', region_name=REGION)

def get_agent_id():
    """Retrieves Agent ID to determine Log Group name"""
    try:
        response = bedrock_agent_client.list_agents(maxResults=10)
        for agent in response['agentSummaries']:
            if agent['agentName'] == AGENT_NAME:
                return agent['agentId']
    except Exception:
        pass
    print("❌ Error: Agent not found.")
    sys.exit(1)

def get_role_arn():
    """Retrieves the Role ARN"""
    try:
        return iam_client.get_role(RoleName=ROLE_NAME)['Role']['Arn']
    except Exception as e:
        print(f"❌ Error retrieving role: {e}")
        sys.exit(1)

def enable_bedrock_logging():
    print(f"🔌 Turning on Logging Switch for: {AGENT_NAME}")
    
    agent_id = get_agent_id()
    role_arn = get_role_arn()
    
    # The Log Group we created in the previous step
    target_log_group = f"/aws/bedrock/agent/{agent_id}"
    
    print(f"   🎯 Target: {target_log_group}")
    print(f"   👤 Role: {ROLE_NAME}")

    try:
        # CLEANED UP CONFIGURATION:
        # We removed 'largeDataDeliveryS3Config' and 's3Config' completely.
        # If we don't send them, AWS understands we only want CloudWatch.
        bedrock_client.put_model_invocation_logging_configuration(
            loggingConfig={
                'cloudWatchConfig': {
                    'logGroupName': target_log_group,
                    'roleArn': role_arn
                },
                'textDataDeliveryEnabled': True,
                'imageDataDeliveryEnabled': True,
                'embeddingDataDeliveryEnabled': True
            }
        )
        print("\n✅ SWITCH ON! Bedrock is now sending logs to CloudWatch.")
        print("⚠️  Note: It may take 1-2 minutes for logs to appear.")
        
    except Exception as e:
        print(f"❌ Error enabling logging: {e}")

if __name__ == "__main__":
    enable_bedrock_logging()