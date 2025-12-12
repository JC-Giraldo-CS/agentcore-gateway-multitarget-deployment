import json
import numpy as np
import faiss
import boto3
import time
from typing import List, Dict

# Configuration
INDEX_FILE = "gateway_tool_index.json"
TEST_SET_FILE = "stress_test.json"
MODEL_ID = "amazon.titan-embed-text-v2:0"

def get_bedrock_client():
    return boto3.client("bedrock-runtime", region_name="us-east-1")

def get_embedding(client, text):
    """Generates embedding for a single query"""
    try:
        body = json.dumps({"inputText": text, "dimensions": 1024, "normalize": True})
        response = client.invoke_model(modelId=MODEL_ID, body=body, contentType="application/json")
        return json.loads(response.get("body").read()).get("embedding")
    except Exception as e:
        print(f"Error embedding query '{text}': {e}")
        return [0.0] * 1024 # Return zero vector on error

def load_system():
    """Rebuilds the FAISS index in memory"""
    print(f"Loading index from {INDEX_FILE}...")
    with open(INDEX_FILE, 'r') as f:
        tools_data = json.load(f)
    
    embeddings = [t['embedding'] for t in tools_data]
    
    # Faiss requires float32 numpy arrays
    dataset = np.array(embeddings).astype('float32')
    
    # IndexFlatIP = Inner Product (Cosine Similarity if normalized)
    index = faiss.IndexFlatIP(1024)
    index.add(dataset)
    
    return index, tools_data

def evaluate():
    print("\n--- 🏁 STARTING EVALUATION PROTOCOL 🏁 ---")
    
    # 1. Load Data
    try:
        with open(TEST_SET_FILE, 'r') as f:
            test_set = json.load(f)
    except FileNotFoundError:
        print(f"CRITICAL: {TEST_SET_FILE} not found.")
        return

    index, tools_data = load_system()
    client = get_bedrock_client()
    
    # 2. Initialize Metrics
    hits_at_1 = 0
    hits_at_5 = 0
    mrr_sum = 0
    total = len(test_set)
    
    print(f"\nTaking the exam... ({total} questions)")
    print("-" * 60)
    
    # 3. Run the Loop
    start_time = time.time()
    
    for i, test_case in enumerate(test_set):
        query = test_case['query']
        expected_id = test_case['expected_tool_id']
        
        # Get Vector
        query_vec = np.array([get_embedding(client, query)]).astype('float32')
        
        # Search (Get Top 5)
        # D = Distances (Scores), I = Indices
        D, I = index.search(query_vec, 5)
        
        # Resolve IDs
        retrieved_ids = [tools_data[idx]['tool_id'] for idx in I[0]]
        
        # --- Check correctness ---
        # 1. Was it the very first result?
        if retrieved_ids[0] == expected_id:
            hits_at_1 += 1
            
        # 2. Was it in the top 5?
        if expected_id in retrieved_ids:
            hits_at_5 += 1
            
            # Calculate Rank for MRR (1st place = 1.0, 2nd = 0.5, 3rd = 0.33...)
            rank = retrieved_ids.index(expected_id) + 1
            mrr_sum += (1.0 / rank)
            
            # Optional: Print misses only to debug
            # print(f"✅ Q{i+1}: Found at Rank {rank}")
        else:
            # Print failures to understand why
            print(f"❌ Q{i+1} MISS: '{query}'")
            print(f"   Expected: {expected_id}")
            print(f"   Got Top 1: {retrieved_ids[0]} (Score: {D[0][0]:.4f})")
    
    duration = time.time() - start_time
    
    # 4. Final Report
    print("\n" + "="*40)
    print("       📊 FINAL SCORECARD (BASELINE)       ")
    print("="*40)
    print(f"Total Queries Evaluated: {total}")
    print(f"Execution Time:          {duration:.2f}s")
    print("-" * 40)
    print(f"Precision@1 (Exact Match): {hits_at_1/total:.2%}  <-- Users getting right tool instantly")
    print(f"Recall@5 (Agent Success):  {hits_at_5/total:.2%}  <-- Agent seeing the right tool")
    print(f"MRR (Quality of Ranking):  {mrr_sum/total:.4f}   <-- Max 1.0")
    print("="*40)

if __name__ == "__main__":
    evaluate()