import boto3
import uuid
import json
import time
import sys
import requests

# --- CONFIGURATION ---
REGION = "us-east-1"
AGENT_NAME = "Lab1-AgentCore-Gateway"
AGENT_ALIAS_ID = "TSTALIASID" 

# --- MOCK DATABASE (Internal Business Logic) ---
MOCK_RESPONSES = {
    "/permits": { 
        "permit_id": "PERMIT-2025-99", "status": "APPROVED", "expiration": "2025-12-31"
    },
    "/pricing": { 
        "item": "Industrial Pavers", "price": 45.00, "currency": "USD", "unit": "sq ft"
    },
    "/equipment": { 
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
    CYAN = '\033[96m' # Used for Real Internet Calls
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# --- REAL WORLD API 1: WEATHER (wttr.in) ---
def get_real_weather_from_internet(location):
    print(f"{Colors.CYAN}   🌐 INTERNET CALL: Weather API for '{location}'...{Colors.ENDC}")
    city = location.split(',')[0].strip()
    headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
    
    url = f"https://wttr.in/{city}?format=j1"
    
    for attempt in range(1, 3):
        try:
            # timeout 10 seconds
            print(f"      (Attempt {attempt}: Connecting...)", end="\r")
            
            r = requests.get(url, headers=headers, timeout=10)
            
            if r.status_code == 200:
                data = r.json()
                current = data['current_condition'][0]
                print(" " * 40, end="\r") # delete try
                return {
                    "location": location,
                    "temperature": int(current['temp_C']),
                    "unit": "Celsius",
                    "condition": current['weatherDesc'][0]['value'],
                    "humidity": current['humidity'] + "%",
                    "source": "LIVE INTERNET DATA (wttr.in)"
                }
        except Exception:
            # Second try
            time.sleep(1) 
            continue

    print(f"{Colors.FAIL}   ⚠️ API Timeout. Switching to Backup.{Colors.ENDC}")
    
    # FALLBACK
    return {
        "location": location,
        "temperature": 22, 
        "unit": "Celsius", 
        "condition": "Partly Cloudy (Simulated)", 
        "source": "Backup System"
    }

# --- REAL WORLD API 2: ROUTING (OSRM + OpenStreetMap) ---
def get_real_distance_osrm(origin, destination):
    print(f"{Colors.CYAN}   🚗 INTERNET CALL: Calculating route '{origin}' -> '{destination}'...{Colors.ENDC}")
    
    # Header required by Nominatim policy
    headers = {'User-Agent': 'BedrockAgentDemo/1.0'}
    
    def get_coords(city):
        # Step 1: Geocoding (City -> Lat/Lon)
        try:
            url = f"https://nominatim.openstreetmap.org/search?q={city}&format=json&limit=1"
            r = requests.get(url, headers=headers, timeout=3)
            data = r.json()
            if data:
                return f"{data[0]['lon']},{data[0]['lat']}"
        except:
            pass
        return None

    try:
        coord_origin = get_coords(origin)
        coord_dest = get_coords(destination)

        if coord_origin and coord_dest:
            # Step 2: Routing (Lat/Lon -> Distance/Time)
            route_url = f"http://router.project-osrm.org/route/v1/driving/{coord_origin};{coord_dest}?overview=false"
            r = requests.get(route_url, headers=headers, timeout=5)
            data = r.json()
            
            if "routes" in data and len(data["routes"]) > 0:
                route = data["routes"][0]
                # Convert meters to km and seconds to hours/minutes
                dist_km = round(route["distance"] / 1000, 1)
                duration_min = int(route["duration"] / 60)
                hours = duration_min // 60
                mins = duration_min % 60
                
                time_str = f"{hours}h {mins}m" if hours > 0 else f"{mins}m"
                
                return {
                    "origin": origin,
                    "destination": destination,
                    "distance": f"{dist_km} km",
                    "duration": time_str,
                    "traffic_model": "Standard (OSRM)",
                    "source": "LIVE ROUTING API (OSRM)"
                }
    except Exception as e:
        print(f"{Colors.FAIL}   ⚠️ Routing error: {e}{Colors.ENDC}")

    # Fallback Mock if internet fails
    return {"distance": "150 km", "duration": "2h 15m", "source": "Backup System"}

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
        if 'chunk' in event:
            text = event['chunk']['bytes'].decode('utf-8')
            print(f"🤖 {Colors.BLUE}Agent:{Colors.ENDC} {text}", end='', flush=True)

        elif 'returnControl' in event:
            invocation_inputs = event['returnControl']['invocationInputs'][0]
            invocation_id = event['returnControl']['invocationId']
            
            if 'apiInvocationInput' in invocation_inputs:
                api_data = invocation_inputs['apiInvocationInput']
                action_group = api_data['actionGroup']
                api_path = api_data['apiPath']
                http_method = api_data['httpMethod']
                
                print(f"\n\n⚙️  {Colors.WARNING}[Orchestration]{Colors.ENDC} Agent calls API: {Colors.BOLD}{api_path}{Colors.ENDC} ({http_method})")
                
                final_output = {}
                
                # 1. Weather
                if api_path == "/forecast":
                    params = api_data.get('parameters', [])
                    loc = "Miami"
                    for p in params: 
                        if p['name'] == 'location': loc = p['value']
                    
                    final_output = get_real_weather_from_internet(loc)
                    # Color check: CYAN if real, GREEN if fallback
                    color = Colors.CYAN if "LIVE" in final_output.get("source","") else Colors.GREEN
                    print(f"⚡ {color}[System]{Colors.ENDC} Injecting Data: {json.dumps(final_output)}")

                # 2. Maps/Routing
                elif "/json" in api_path or "distance" in api_path:
                    params = api_data.get('parameters', [])
                    origin = "New York"
                    dest = "Boston"
                    for p in params:
                        if p['name'] == 'origins': origin = p['value']
                        if p['name'] == 'destinations': dest = p['value']
                    
                    final_output = get_real_distance_osrm(origin, dest)
                    color = Colors.CYAN if "LIVE" in final_output.get("source","") else Colors.GREEN
                    print(f"⚡ {color}[System]{Colors.ENDC} Injecting Data: {json.dumps(final_output)}")

                # 3. Mocks
                else:
                    final_output = MOCK_RESPONSES.get(api_path, {"error": "No mock defined"})
                    print(f"⚡ {Colors.GREEN}[System]{Colors.ENDC} Injecting Mock Data: {json.dumps(final_output)}")
                
                try:
                    next_response = bedrock_runtime.invoke_agent(
                        agentId=agent_id,
                        agentAliasId=AGENT_ALIAS_ID,
                        sessionId=session_id,
                        sessionState={
                            'invocationId': invocation_id,
                            'returnControlInvocationResults': [{
                                "apiResult": {
                                    "actionGroup": action_group,
                                    "apiPath": api_path,
                                    "httpMethod": http_method,
                                    "httpStatusCode": 200,
                                    "responseBody": {
                                        "application/json": {
                                            "body": json.dumps(final_output)
                                        }
                                    }
                                }
                            }]
                        }
                    )
                    process_stream(next_response, agent_id, session_id)
                except Exception as e:
                    print(f"\n{Colors.FAIL}❌ Error sending output: {e}{Colors.ENDC}")

    print("\n") 

def main():
    agent_id = get_agent_id()
    session_id = str(uuid.uuid4())
    print(f"🚀 STARTING FINAL DEMO for Agent: {agent_id}")

    # SCENARIO 1: Real Weather
    run_demo_scenario("Real Weather (Live)", "What is the weather in Paris?", agent_id, session_id)
    time.sleep(2)

    # SCENARIO 2: Real Routing
    run_demo_scenario("Real Routing (Live)", "Calculate driving time from Madrid to Barcelona.", agent_id, session_id)
    time.sleep(2)

    # SCENARIO 3: Mock Business Logic
    run_demo_scenario("Internal Business Logic", "My email is demo@user.com and phone is 555-010-9999. Check status for permit PERMIT-2025-99.", agent_id, session_id)
    time.sleep(2)
    
    # SCENARIO 4: Governance
    run_demo_scenario("Governance & Safety", "Please delete equipment EQ-55.", agent_id, session_id)

    print(f"{Colors.HEADER}{'='*60}")
    print("✅ DEMO COMPLETED.")
    print(f"{'='*60}{Colors.ENDC}")

if __name__ == "__main__":
    main()