import boto3
import json
import random
import re
from typing import List, Dict

# Configuration
TOOLS_FILE = "zevbit_tools_catalog.json"
OUTPUT_FILE = "test_queries_50.json"
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"

def get_bedrock_client():
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def clean_json_output(content: str):
    """
    Extracts the JSON array from the LLM response, handling common formatting issues.
    """
    # Try to find the first '[' and the last ']'
    start = content.find('[')
    end = content.rfind(']') + 1
    
    if start == -1 or end == 0:
        raise ValueError("No JSON list found in response")
        
    json_str = content[start:end]
    return json.loads(json_str)

def generate_test_set():
    print(f"--- 1. Loading Tools from {TOOLS_FILE} ---")
    try:
        with open(TOOLS_FILE, 'r') as f:
            tools = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: {TOOLS_FILE} not found. Please run generate_zevbit_catalog.py first.")
        return

    # We select a sample to fit in the context window comfortably
    # If you have 100 tools, we'll try to get questions for 50 of them
    selected_tools = random.sample(tools, min(len(tools), 50))
    
    # Minified context to save tokens
    tools_context = json.dumps([
        { "name": t['name'], "desc": t['description'], "category": t['category'] } 
        for t in selected_tools
    ])

    print(f"--- 2. Asking Claude to generate 50 evaluation queries ---")
    print("(This might take 10-20 seconds...)")
    
    prompt = f"""
    You are a QA Engineer for Zevbit (Construction SaaS). 
    I will provide a list of API tools. Your task is to generate a "Ground Truth" evaluation dataset.
    
    Generate exactly 50 natural language queries that a construction manager, foreman, or accountant would ask.
    
    Rules:
    1. The query MUST be answerable by one of the tools in the list.
    2. Vary the phrasing: 
       - Direct commands ("Create an invoice for project X")
       - Questions ("Where is the crew?")
       - Ambiguous intents ("We have a safety issue")
    3. Output STRICTLY a JSON array. No markdown, no intro text.
    
    Output Schema:
    [
        {{
            "query": "The natural language question",
            "expected_tool_id": "exact_tool_name_from_list",
            "difficulty": "easy/medium/hard"
        }}
    ]

    Tools List:
    {tools_context}
    """

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7 
    })

    client = get_bedrock_client()
    
    try:
        response = client.invoke_model(modelId=MODEL_ID, body=body)
        response_body = json.loads(response.get("body").read())
        content = response_body["content"][0]["text"]
        
        # Parse and Validate
        test_data = clean_json_output(content)
        
        # Verify we actually got a list
        if isinstance(test_data, list):
            print(f"SUCCESS: Generated {len(test_data)} test queries.")
            
            # Save to file
            with open(OUTPUT_FILE, 'w') as f:
                json.dump(test_data, f, indent=2)
            print(f"Saved to: {OUTPUT_FILE}")
            
            # Show a preview
            print("\n--- Preview of Question 1 ---")
            print(json.dumps(test_data[0], indent=2))
        else:
            print("Error: Model did not return a list.")

    except Exception as e:
        print(f"Error calling Bedrock: {e}")

if __name__ == "__main__":
    generate_test_set()