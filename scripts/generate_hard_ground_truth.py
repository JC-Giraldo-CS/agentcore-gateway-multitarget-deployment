import boto3
import json
import time
from typing import List, Dict

# Configuration
TOOLS_FILE = "zevbit_tools_catalog.json"
OUTPUT_FILE = "test_queries_full_hard.json" # New filename
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"

def get_bedrock_client():
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def clean_json_output(content: str):
    start = content.find('[')
    end = content.rfind(']') + 1
    if start == -1: return []
    return json.loads(content[start:end])

def generate_queries_for_chunk(client, tools_chunk: List[Dict], category_name: str):
    """
    Generates questions specifically avoiding the tool's description keywords.
    """
    print(f"   > Generating 'Hard Mode' queries for {len(tools_chunk)} tools in {category_name}...")
    
    # Context only needs names and descriptions
    tools_context = json.dumps([{ "name": t['name'], "desc": t['description'] } for t in tools_chunk])
    
    prompt = f"""
    You are simulating a busy, non-technical construction worker using Zevbit.
    I have a list of API tools for the '{category_name}' category.
    
    Task: Generate 1 test query for EACH tool in the list.
    
    CRITICAL RULES (Hard Mode):
    1. DO NOT use the exact words found in the tool description. Use synonyms.
       (e.g., If desc says "Modify Estimate", user says "Change the price").
    2. Use short, informal language. Maybe some slang.
    3. The intent must still be clear enough for a human to understand.
    
    Output STRICTLY a JSON array:
    [
        {{ "query": "The informal user question", "expected_tool_id": "exact_tool_name" }}
    ]

    Tools:
    {tools_context}
    """

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.8 # Higher temperature = more creativity/variance
    })

    try:
        response = client.invoke_model(modelId=MODEL_ID, body=body)
        response_body = json.loads(response.get("body").read())
        return clean_json_output(response_body["content"][0]["text"])
    except Exception as e:
        print(f"Error: {e}")
        return []

def main():
    print(f"--- Loading Tools from {TOOLS_FILE} ---")
    with open(TOOLS_FILE, 'r') as f:
        tools = json.load(f)
    
    # Group tools by category to process in chunks
    tools_by_category = {}
    for tool in tools:
        cat = tool.get('category', 'uncategorized')
        if cat not in tools_by_category:
            tools_by_category[cat] = []
        tools_by_category[cat].append(tool)
    
    client = get_bedrock_client()
    all_test_queries = []
    
    # Process each category
    for category, category_tools in tools_by_category.items():
        queries = generate_queries_for_chunk(client, category_tools, category)
        all_test_queries.extend(queries)
        time.sleep(1) # Kindness to the API
        
    print(f"\nSUCCESS: Generated {len(all_test_queries)} hard queries covering all categories.")
    
    # Save
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(all_test_queries, f, indent=2)
    print(f"Saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()