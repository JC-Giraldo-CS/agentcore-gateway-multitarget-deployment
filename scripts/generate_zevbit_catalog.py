import boto3
import json
import random
import time
from typing import List, Dict, Any
from botocore.exceptions import ClientError

# Configuration
# Using Claude 3 Haiku for speed and cost-efficiency in bulk generation
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0" 
OUTPUT_FILE = "zevbit_tools_catalog.json"
TOTAL_TOOLS_TARGET = 100

# Zevbit-specific Domain Categories
CATEGORIES = [
    "Field Operations (Daily Logs, Incidents, Safety)",
    "Financials (Invoices, Estimates, Change Orders)",
    "Scheduling & Dispatch (Crew, Route Optimization)",
    "CRM & Sales (Leads, Proposals, Client Comms)",
    "Inventory & Equipment (Warehouse, GPS Tracking)"
]

TARGET_TYPES = ["lambda_function", "api_gateway", "mcp_server"]
TARGET_WEIGHTS = [0.3, 0.5, 0.2]  # 30% Lambda, 50% APIGW, 20% MCP

def get_bedrock_client():
    """Initializes the Bedrock Runtime client."""
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def generate_tools_for_category(client, category: str, count: int) -> List[Dict[str, Any]]:
    """
    Asks Claude to generate a list of JSON tool definitions for a specific category.
    """
    print(f"--- Generating {count} tools for category: {category} ---")

    prompt = f"""
    You are the Senior API Architect for 'Zevbit', a leading construction and field service management software.
    
    Generate {count} unique API tool definitions related strictly to: {category}.
    
    Output strictly a JSON array of objects. No markdown, no conversational text.
    Each object must adhere to this schema:
    {{
        "name": "snake_case_tool_name",
        "description": "Detailed business description (50-80 words). Mix technical terms with business value.",
        "parameters": {{ "param_name": "type" }},
        "tags": ["list", "of", "3", "tags"]
    }}
    
    Ensure tool names are realistic for a construction SaaS (e.g., 'create_change_order', 'get_crew_gps').
    Make descriptions diverse: some concise, some detailed.
    """

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4000,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    })

    try:
        response = client.invoke_model(
            modelId=MODEL_ID,
            body=body
        )
        response_body = json.loads(response.get("body").read())
        content = response_body["content"][0]["text"]
        
        # Extract JSON from potential text wrapping
        start_index = content.find('[')
        end_index = content.rfind(']') + 1
        json_str = content[start_index:end_index]
        
        tools = json.loads(json_str)
        
        # Post-processing to match Lab requirements
        enhanced_tools = []
        for tool in tools:
            # Add metadata required by the Lab story
            tool["tool_id"] = tool["name"] # use name as ID
            tool["category"] = category.split()[0].lower()
            tool["target_type"] = random.choices(TARGET_TYPES, weights=TARGET_WEIGHTS, k=1)[0]
            
            # Simulate a simplified response schema
            tool["response_schema"] = {
                "type": "object",
                "properties": {
                    "status": "string",
                    "data": "object"
                }
            }
            enhanced_tools.append(tool)
            
        return enhanced_tools

    except ClientError as e:
        print(f"ERROR: Bedrock invocation failed: {e}")
        return []
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse LLM output: {e}")
        return []

def main():
    bedrock = get_bedrock_client()
    full_catalog = []
    
    tools_per_category = TOTAL_TOOLS_TARGET // len(CATEGORIES)
    
    for category in CATEGORIES:
        tools = generate_tools_for_category(bedrock, category, tools_per_category)
        full_catalog.extend(tools)
        time.sleep(1) # Rate limit kindness
        
    # Save to file
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(full_catalog, f, indent=2)
        
    print(f"\nSUCCESS: Generated {len(full_catalog)} tools.")
    print(f"Catalog saved to: {OUTPUT_FILE}")
    
    # Validation Sample
    print("\n--- Sample Tool ---")
    print(json.dumps(full_catalog[0], indent=2))

if __name__ == "__main__":
    main()