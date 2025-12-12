import boto3
import json
import numpy as np
import faiss
import time
from typing import List, Dict, Tuple

# Configuration
INDEX_FILE = "gateway_tool_index.json"
MODEL_ID = "amazon.titan-embed-text-v2:0"
TOP_K_RESULTS = 5

def get_bedrock_client():
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def load_index_data():
    """Loads the tool data and vectors from the JSON file."""
    print(f"Loading index from {INDEX_FILE}...")
    try:
        with open(INDEX_FILE, 'r') as f:
            data = json.load(f)
        return data
    except FileNotFoundError:
        print(f"ERROR: {INDEX_FILE} not found. Run build_gateway_index.py first.")
        exit(1)

def build_faiss_index(tools_data: List[Dict]) -> Tuple[faiss.Index, np.ndarray]:
    """
    Converts Python lists to Numpy arrays and builds the FAISS index.
    """
    # Extract embeddings
    embeddings_list = [tool['embedding'] for tool in tools_data]
    
    # Convert to float32 numpy array (Required by FAISS)
    dimension = len(embeddings_list[0])
    dataset = np.array(embeddings_list).astype('float32')
    
    # Check dimensionality
    print(f"Building FAISS index for {len(dataset)} vectors of dimension {dimension}...")
    
    # We use IndexFlatIP (Inner Product) because Titan v2 embeddings are normalized.
    # IP on normalized vectors == Cosine Similarity.
    index = faiss.IndexFlatIP(dimension)
    index.add(dataset)
    
    return index, dataset

def get_query_embedding(client, text: str) -> np.ndarray:
    """Generates embedding for the user query."""
    body = json.dumps({
        "inputText": text,
        "dimensions": 1024,
        "normalize": True
    })
    
    response = client.invoke_model(
        modelId=MODEL_ID,
        body=body,
        accept="application/json",
        contentType="application/json"
    )
    response_body = json.loads(response.get("body").read())
    embedding = response_body.get("embedding")
    
    # Convert to numpy array with shape (1, dimension)
    return np.array([embedding]).astype('float32')

def search_tools(query: str, index: faiss.Index, tools_data: List[Dict], client):
    """Orchestrates the search process."""
    print(f"\nQuery: '{query}'")
    
    # 1. Vectorize Query
    start_time = time.time()
    query_vector = get_query_embedding(client, query)
    
    # 2. Search in FAISS
    # D = Distances (Scores), I = Indices of the nearest neighbors
    D, I = index.search(query_vector, TOP_K_RESULTS)
    end_time = time.time()
    
    latency = (end_time - start_time) * 1000
    print(f"Search completed in {latency:.2f} ms")
    print("-" * 60)
    
    # 3. Display Results
    for rank, (score, idx) in enumerate(zip(D[0], I[0])):
        tool = tools_data[idx]
        print(f"Rank {rank+1} | Score: {score:.4f} | Tool: {tool['name']}")
        print(f"   Category: {tool['category']}")
        print(f"   Excerpt: {tool['description'][:100]}...")
        print("-" * 60)

def main():
    # Setup
    bedrock = get_bedrock_client()
    tools_data = load_index_data()
    faiss_index, _ = build_faiss_index(tools_data)
    
    # Interactive Loop
    print("\n=== Zevbit Semantic Search Engine (FAISS) ===")
    print("Type 'exit' to quit.\n")
    
    while True:
        user_query = input("Enter your search query: ")
        if user_query.lower() in ['exit', 'quit']:
            break
        
        if user_query.strip():
            search_tools(user_query, faiss_index, tools_data, bedrock)

if __name__ == "__main__":
    main()