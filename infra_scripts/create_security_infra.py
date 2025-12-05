import boto3
import json
import time

# Configuration
REGION = "us-east-1"
SECRET_NAME_APIKEY = "lab1/supplier/api-key"
SECRET_NAME_OAUTH = "lab1/maps/oauth"
ROLE_NAME = "Lab1-AgentGateway-ExecutionRole"

# AWS Clients
secrets_client = boto3.client('secretsmanager', region_name=REGION)
iam_client = boto3.client('iam', region_name=REGION)

def create_secret(name, secret_dict):
    """Creates (or updates) a secret in Secrets Manager"""
    print(f"🔒 Processing secret: {name}...")
    secret_string = json.dumps(secret_dict)
    try:
        response = secrets_client.create_secret(
            Name=name, Description=f"Secret for Lab1 - {name}", SecretString=secret_string
        )
        print(f"   ✅ Created successfully.")
        return response['ARN']
    except secrets_client.exceptions.ResourceExistsException:
        print(f"   ⚠️ Secret already existed. Retrieving ARN...")
        response = secrets_client.describe_secret(SecretId=name)
        return response['ARN']

def create_execution_role(role_name):
    print(f"👤 Processing IAM Role: {role_name}...")
    
    # 1. Trust Policy (Allow Bedrock to assume the role)
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{"Effect": "Allow", "Principal": {"Service": "bedrock.amazonaws.com"}, "Action": "sts:AssumeRole"}]
    }

    try:
        iam_client.create_role(
            RoleName=role_name, AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="Role for AgentCore Gateway"
        )
        print("   ✅ Role verified.")
    except iam_client.exceptions.EntityAlreadyExistsException:
        print("   ℹ️  Role already existed.")

    # 2. Permissions Policy A: Secrets (Managed)
    iam_client.attach_role_policy(RoleName=role_name, PolicyArn="arn:aws:iam::aws:policy/SecretsManagerReadWrite")
    
    # 3. Permissions Policy B: Bedrock Model Invocation (Inline)
    bedrock_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Sid": "AllowModelInvocation", "Effect": "Allow", "Action": ["bedrock:InvokeModel"],
            "Resource": [
                "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
                "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
            ]
        }]
    }
    iam_client.put_role_policy(RoleName=role_name, PolicyName='BedrockInvokePolicy', PolicyDocument=json.dumps(bedrock_policy))

    # 4. Permissions Policy C: CloudWatch Logs (Inline) - NEW FOR STORY 2
    logs_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Sid": "AllowLogging", "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents",
                "logs:DescribeLogGroups",
                "logs:DescribeLogStreams"
            ],
            "Resource": "*" 
        }]
    }
    iam_client.put_role_policy(RoleName=role_name, PolicyName='AgentLoggingPolicy', PolicyDocument=json.dumps(logs_policy))
    print("   ✅ CloudWatch Logs permission attached.")
    
    time.sleep(2)
    role = iam_client.get_role(RoleName=role_name)
    return role['Role']['Arn']

def main():
    print("🚀 Updating security for Story 2...\n")
    create_secret(SECRET_NAME_APIKEY, {"x-api-key": "super-secret-mock-key-123"})
    create_secret(SECRET_NAME_OAUTH, {"client_id": "dummy", "client_secret": "dummy", "token_url": "https://o.c"})
    role_arn = create_execution_role(ROLE_NAME)
    print(f"\n✅ SECURITY UPDATED. Role ARN: {role_arn}")

if __name__ == "__main__":
    main()