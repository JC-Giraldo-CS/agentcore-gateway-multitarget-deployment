import boto3
import json
import time
from typing import List, Dict, Any

# Configuration
INPUT_FILE = "zevbit_tools_catalog.json"
OUTPUT_FILE = "gateway_tool_index.json"
# Using Titan Embeddings v2 for high performance and lower cost
MODEL_ID = "amazon.titan-embed-text-v2:0"

def get_bedrock_client():
    """Initializes the Bedrock Runtime client."""
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def generate_embedding(client, text: str) -> List[float]:
    """
    Invokes Titan Embeddings v2 to convert text into a vector.
    """
    body = json.dumps({
        "inputText": text,
        "dimensions": 1024, # Explicitly requesting 1024 dims
        "normalize": True   # Helps with cosine similarity later
    })

    try:
        response = client.invoke_model(
            modelId=MODEL_ID,
            body=body,
            accept="application/json",
            contentType="application/json"
        )
        response_body = json.loads(response.get("body").read())
        return response_body.get("embedding")
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return []

def build_index():
    print(f"--- Starting Index Build Process ---")
    print(f"Reading tools from: {INPUT_FILE}")
    
    try:
        with open(INPUT_FILE, 'r') as f:
            tools = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: Could not find {INPUT_FILE}. Did you run generate_zevbit_catalog.py?")
        return

    bedrock = get_bedrock_client()
    indexed_tools = []
    
    total = len(tools)
    print(f"Found {total} tools. Generating embeddings using {MODEL_ID}...")

    for i, tool in enumerate(tools):
        # Create a rich semantic representation of the tool
        # We mix Name, Category, and Description for better retrieval context
        semantic_text = f"Tool Name: {tool['name']}. Category: {tool['category']}. Description: {tool['description']} Tags: {', '.join(tool.get('tags', []))}"
        
        embedding = generate_embedding(bedrock, semantic_text)
        
        if embedding:
            # We store the tool definition PLUS its vector
            indexed_tool = tool.copy()
            indexed_tool["embedding"] = embedding
            indexed_tools.append(indexed_tool)
            
        # Simple progress indicator
        if (i + 1) % 10 == 0:
            print(f"Processed {i + 1}/{total} tools...")
            
        # Rate limiting precaution (Titan is fast, but good practice)
        time.sleep(0.1)

    print(f"\n--- Indexing Complete ---")
    print(f"Successfully embedded {len(indexed_tools)} tools.")
    
    # Save the index
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(indexed_tools, f)
        
    print(f"Index saved to: {OUTPUT_FILE}")
    print(f"File size note: Vectors are large, file will be significantly bigger than catalog.")

if __name__ == "__main__":
    build_index()