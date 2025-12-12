import boto3
import json
import os
import time
import hashlib
from decimal import Decimal

# Initialize DynamoDB resource outside the handler for connection reuse
dynamodb = boto3.resource('dynamodb')
CACHE_TABLE_NAME = os.environ.get('CACHE_TABLE_NAME')

def get_cache_key(prefix, payload):
    """Generates a unique key based on the request content."""
    # Sort keys to ensure {"a":1, "b":2} generates the same hash as {"b":2, "a":1}
    serialized = json.dumps(payload, sort_keys=True)
    hash_obj = hashlib.md5(serialized.encode('utf-8'))
    return f"{prefix}#{hash_obj.hexdigest()}"

def cached_handler(prefix, ttl_seconds=300):
    """
    Decorator: Wraps a Lambda function to add automatic Caching.
    
    Args:
        prefix (str): Prefix for the cache key (e.g., 'COST', 'INVOICE').
        ttl_seconds (int): Time To Live in seconds (Default: 5 min).
    """
    def decorator(func):
        def wrapper(event, context):
            print(f"🛡️ Resilience Wrapper Invoked for {prefix}")
            
            # Fail-open: If no cache table is configured, skip caching logic
            if not CACHE_TABLE_NAME:
                print("⚠️ No Cache Table configured. Skipping cache layer.")
                return func(event, context)

            try:
                # 1. Parse Body to generate the unique key
                body = event
                if 'body' in event:
                    if isinstance(event['body'], str):
                        body = json.loads(event['body'])
                    else:
                        body = event['body']
                
                cache_key = get_cache_key(prefix, body)
                table = dynamodb.Table(CACHE_TABLE_NAME)

                # 2. Try to Read from Cache (Read-Through)
                response = table.get_item(Key={'cache_key': cache_key})
                
                if 'Item' in response:
                    item = response['Item']
                    # Manual TTL check (DynamoDB deletion is eventually consistent)
                    current_time = int(time.time())
                    if item['expires_at'] > current_time:
                        print(f"⚡ CACHE HIT: {cache_key}")
                        return {
                            "statusCode": 200,
                            "headers": {
                                "Content-Type": "application/json", 
                                "X-Cache": "HIT",
                                "Access-Control-Allow-Origin": "*"
                            },
                            "body": item['response_payload'] # Stored as a JSON string
                        }
                    else:
                        print(f"⏱️ CACHE EXPIRED: {cache_key}")

                # 3. Cache Miss: Execute the real business logic
                print(f"🐢 CACHE MISS: Executing logic...")
                result = func(event, context)

                # 4. Write to Cache (Write-Through) only if successful (200/201)
                if result.get('statusCode') in [200, 201]:
                    expiration = int(time.time()) + ttl_seconds
                    
                    # We store the response body as a string to avoid complex nested JSON mapping in DynamoDB
                    table.put_item(Item={
                        'cache_key': cache_key,
                        'expires_at': expiration,
                        'response_payload': result['body']
                    })
                    print(f"💾 Saved to Cache. Expires in {ttl_seconds}s")
                
                return result

            except Exception as e:
                print(f"❌ Cache Layer Error (Fail-Safe): {str(e)}")
                # If cache fails, execute the function anyway to avoid disrupting the user
                return func(event, context)
                
        return wrapper
    return decorator