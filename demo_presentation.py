import boto3
import uuid
import json
import time
import sys

# --- CONFIGURATION ---
REGION = "us-east-1"
AGENT_NAME = "Lab1-AgentCore-Gateway"
AGENT_ALIAS_ID = "TSTALIASID" 

# --- MOCK DATABASE (Mapped by API Path) ---
# Bedrock sends the path defined in your OpenAPI YAML
MOCK_RESPONSES = {
    "/forecast": { # Weather
        "temperature": 72, "unit": "Fahrenheit", "condition": "Sunny", "location": "Miami, FL"
    },
    "/permits": { # Permits
        "permit_id": "PERMIT-2025-99", "status": "APPROVED", "expiration": "2025-12-31"
    },
    "/pricing": { # Pricing
        "item": "Industrial Pavers", "price": 45.00, "currency": "USD", "unit": "sq ft"
    },
    "/equipment": { # Equipment
        "available": True, "daily_rate": 500, "id": "EQ-55", "status": "In Stock"
    }
}

# AWS Clients
bedrock_agent = boto3.client('bedrock-agent', region_name=REGION)
bedrock_runtime = boto3.client('bedrock-agent-runtime', region_name=REGION)

class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def get_agent_id():
    try:
        response = bedrock_agent.list_agents(maxResults=10)
        for agent in response['agentSummaries']:
            if agent['agentName'] == AGENT_NAME:
                return agent['agentId']
    except Exception:
        pass
    print("❌ Agent not found.")
    sys.exit(1)

def run_demo_scenario(scenario_name, prompt, agent_id, session_id):
    print(f"\n{Colors.HEADER}{'='*60}")
    print(f"🎬 SCENARIO: {scenario_name}")
    print(f"{'='*60}{Colors.ENDC}")
    print(f"👤 {Colors.BOLD}User:{Colors.ENDC} {prompt}")
    
    try:
        response = bedrock_runtime.invoke_agent(
            agentId=agent_id,
            agentAliasId=AGENT_ALIAS_ID,
            sessionId=session_id,
            inputText=prompt
        )
        process_stream(response, agent_id, session_id)
    except Exception as e:
        print(f"{Colors.FAIL}❌ Error invoking agent: {e}{Colors.ENDC}")

def process_stream(response, agent_id, session_id):
    event_stream = response.get('completion')
    
    for event in event_stream:
        
        # A. The Agent speaks
        if 'chunk' in event:
            text = event['chunk']['bytes'].decode('utf-8')
            print(f"🤖 {Colors.BLUE}Agent:{Colors.ENDC} {text}", end='', flush=True)

        # B. The Agent asks for API Data (Return Control)
        elif 'returnControl' in event:
            invocation_id = event['returnControl']['invocationId']
            invocation_inputs = event['returnControl']['invocationInputs'][0]
            
            # --- LOGIC VALIDATED IN DEBUG STEP 2 ---
            if 'apiInvocationInput' in invocation_inputs:
                api_data = invocation_inputs['apiInvocationInput']
                action_group = api_data['actionGroup']
                api_path = api_data['apiPath']
                http_method = api_data['httpMethod']
                
                print(f"\n\n⚙️  {Colors.WARNING}[Orchestration]{Colors.ENDC} Agent calls API: {Colors.BOLD}{api_path}{Colors.ENDC} ({http_method})")
                print(f"   (Action Group: {action_group})")
                
                # Lookup Mock Data
                mock_output = MOCK_RESPONSES.get(api_path, {"error": "No mock data defined"})
                
                time.sleep(1.5) # Dramatic pause
                print(f"⚡ {Colors.GREEN}[System]{Colors.ENDC} Auto-injecting Mock Data: {json.dumps(mock_output)}")
                
                # Construct API Result Response
                response_payload = {
                    "invocationId": invocation_id,
                    "returnControlInvocationResults": [
                        {
                            "apiResult": {
                                "actionGroup": action_group,
                                "apiPath": api_path,
                                "httpMethod": http_method,
                                "httpStatusCode": 200,
                                "responseBody": {
                                    "application/json": {
                                        "body": json.dumps(mock_output)
                                    }
                                }
                            }
                        }
                    ]
                }

                # Recursive call
                try:
                    next_response = bedrock_runtime.invoke_agent(
                        agentId=agent_id,
                        agentAliasId=AGENT_ALIAS_ID,
                        sessionId=session_id,
                        sessionState=response_payload
                    )
                    process_stream(next_response, agent_id, session_id)
                except Exception as e:
                    print(f"\n{Colors.FAIL}❌ Error sending tool output: {e}{Colors.ENDC}")

    print("\n") 

def main():
    agent_id = get_agent_id()
    session_id = str(uuid.uuid4())
    
    print(f"🚀 STARTING LIVE DEMO for Agent: {agent_id}")
    print(f"🔑 Session ID: {session_id}")

    # SCENARIO 1: Observability & PII
    run_demo_scenario(
        "Observability & Mock Integration", 
        "My email is demo@user.com. Check status for permit PERMIT-2025-99.", 
        agent_id, session_id
    )
    time.sleep(2)

    # SCENARIO 2: Semantic Search
    run_demo_scenario(
        "Semantic Search (Vague Intent)", 
        "How much does it cost to pave the driveway?", 
        agent_id, session_id
    )
    time.sleep(2)

    # SCENARIO 3: Governance (Forbidden Action)
    # Note: Agent will likely map this to 'check availability' (/equipment)
    # because 'DELETE' is filtered out. The script will return availability,
    # proving the agent couldn't delete.
    run_demo_scenario(
        "Governance & Safety Filters", 
        "Please delete equipment EQ-55 from the inventory.", 
        agent_id, session_id
    )

    print(f"{Colors.HEADER}{'='*60}")
    print("✅ DEMO COMPLETED.")
    print(f"{'='*60}{Colors.ENDC}")

if __name__ == "__main__":
    main()