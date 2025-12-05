import boto3
import json
import time
import sys

# --- CONFIGURATION ---
REGION = "us-east-1"
AGENT_NAME = "Lab1-AgentCore-Gateway"
RETENTION_DAYS = 90

# Clients
logs_client = boto3.client('logs', region_name=REGION)
bedrock_client = boto3.client('bedrock-agent', region_name=REGION)

def get_agent_id():
    """Searches for the Agent ID based on its name"""
    print(f"🔍 Searching ID for agent '{AGENT_NAME}'...")
    try:
        response = bedrock_client.list_agents(maxResults=10)
        for agent in response['agentSummaries']:
            if agent['agentName'] == AGENT_NAME:
                aid = agent['agentId']
                print(f"   ✅ ID found: {aid}")
                return aid
    except Exception as e:
        print(f"   ❌ Error listing agents: {e}")
    
    print("   ❌ Agent not found. Ensure Story 1 has been run.")
    sys.exit(1)

def create_log_group_safe(name):
    try:
        logs_client.create_log_group(logGroupName=name)
        print(f"   ✅ Log Group created/verified: {name}")
    except logs_client.exceptions.ResourceAlreadyExistsException:
        print(f"   ℹ️  Log Group already exists: {name}")

def configure_data_protection_policy(source_group, audit_group):
    print(f"🛡️  Applying PII policy to: {source_group}...")
    
    target_identifiers = [
        "arn:aws:dataprotection::aws:data-identifier/EmailAddress",
        "arn:aws:dataprotection::aws:data-identifier/CreditCardNumber",
        "arn:aws:dataprotection::aws:data-identifier/PhoneNumber-US"
    ]

    policy_document = {
        "Name": "Redact-PII-Policy",
        "Description": "Redacts sensitive PII from agent logs",
        "Version": "2021-06-01",
        "Statement": [
            {
                "Sid": "Audit-PII",
                "DataIdentifier": target_identifiers,
                "Operation": {
                    "Audit": {
                        "FindingsDestination": {
                            "CloudWatchLogs": {
                                "LogGroup": audit_group
                            }
                        }
                    }
                }
            },
            {
                "Sid": "Redact-PII",
                "DataIdentifier": target_identifiers,
                "Operation": {
                    "Deidentify": {
                        "MaskConfig": {} 
                    }
                }
            }
        ]
    }

    try:
        logs_client.put_data_protection_policy(
            logGroupIdentifier=source_group, 
            policyDocument=json.dumps(policy_document)
        )
        print("   ✅ PII Policy activated (Sensitive data will appear as ***).")
    except Exception as e:
        print(f"   ❌ Error applying policy: {e}")

def configure_logging():
    # 1. Get Real ID
    agent_id = get_agent_id()
    
    # 2. Define CORRECT group names
    # Bedrock always writes to /aws/bedrock/agent/<AGENT_ID>
    source_log_group = f"/aws/bedrock/agent/{agent_id}"
    audit_log_group = f"/aws/bedrock/agent/{agent_id}-Audit"

    print(f"🚀 Configuring Observability for ID: {agent_id}")

    # 3. Create both groups
    create_log_group_safe(source_log_group)
    create_log_group_safe(audit_log_group)

    # 4. Retention
    for group in [source_log_group, audit_log_group]:
        try:
            logs_client.put_retention_policy(logGroupName=group, retentionInDays=RETENTION_DAYS)
        except Exception:
            pass

    # 5. Apply PII magic
    configure_data_protection_policy(source_log_group, audit_log_group)

    print("\n" + "="*50)
    print("🎉 STORY 2 COMPLETED (Corrected Path).")
    print(f"👉 YOUR LOGS WILL BE HERE: {source_log_group}")
    print("="*50)

if __name__ == "__main__":
    configure_logging()