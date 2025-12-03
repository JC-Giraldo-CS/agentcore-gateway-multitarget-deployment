#!/usr/bin/env python3
"""
Story 1.1: Deploy AgentCore Gateway with OAuth Authorization

This script deploys an AWS AgentCore Gateway with:
- Cognito OAuth authorizer for inbound authentication
- Secrets Manager credential provider for outbound API auth
- Semantic search enabled
- CloudWatch logging enabled

Usage:
    python deploy_gateway.py

Requirements:
    - AWS credentials configured
    - Permissions for bedrock-agentcore, cognito-idp, secretsmanager
    - Python 3.9+
"""

import boto3
import json
import sys
from typing import Dict, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS Configuration
AWS_REGION = 'us-east-1'
GATEWAY_NAME = 'landscaping-quote-gateway'
USER_POOL_NAME = 'agentcore-gateway-userpool'


class GatewayDeployer:
    """Deploy AWS AgentCore Gateway with OAuth authorization."""

    def __init__(self, region: str = AWS_REGION):
        """Initialize AWS clients."""
        self.region = region
        self.bedrock_agentcore = boto3.client('bedrock-agentcore-control', region_name=region)
        self.cognito = boto3.client('cognito-idp', region_name=region)
        self.sts = boto3.client('sts', region_name=region)

        # Get AWS account ID
        self.account_id = self.sts.get_caller_identity()['Account']
        logger.info(f"Deploying to AWS Account: {self.account_id}, Region: {self.region}")

    def create_cognito_user_pool(self) -> Dict[str, str]:
        """
        Create Cognito User Pool for OAuth authorization.

        Returns:
            Dict with user_pool_id, user_pool_arn, app_client_id, app_client_secret
        """
        logger.info(f"Creating Cognito User Pool: {USER_POOL_NAME}")

        try:
            # Create user pool
            response = self.cognito.create_user_pool(
                PoolName=USER_POOL_NAME,
                Policies={
                    'PasswordPolicy': {
                        'MinimumLength': 8,
                        'RequireUppercase': True,
                        'RequireLowercase': True,
                        'RequireNumbers': True,
                        'RequireSymbols': True
                    }
                },
                Schema=[
                    {
                        'Name': 'email',
                        'AttributeDataType': 'String',
                        'Required': True,
                        'Mutable': True
                    }
                ],
                AutoVerifiedAttributes=['email'],
                Tags={
                    'Environment': 'blue-belt-lab1',
                    'Lab': 'agentcore-gateway-multitarget'
                }
            )

            user_pool_id = response['UserPool']['Id']
            user_pool_arn = response['UserPool']['Arn']
            logger.info(f"Created User Pool: {user_pool_id}")

            # Create app client with OAuth scopes
            client_response = self.cognito.create_user_pool_client(
                UserPoolId=user_pool_id,
                ClientName='gateway-client',
                GenerateSecret=True,
                AllowedOAuthFlows=['client_credentials'],
                AllowedOAuthScopes=['tools/invoke', 'tools/read'],
                AllowedOAuthFlowsUserPoolClient=True,
                SupportedIdentityProviders=['COGNITO']
            )

            app_client_id = client_response['UserPoolClient']['ClientId']
            app_client_secret = client_response['UserPoolClient']['ClientSecret']
            logger.info(f"Created App Client: {app_client_id}")

            return {
                'user_pool_id': user_pool_id,
                'user_pool_arn': user_pool_arn,
                'app_client_id': app_client_id,
                'app_client_secret': app_client_secret
            }

        except self.cognito.exceptions.UserPoolTaggingException as e:
            logger.error(f"Failed to tag user pool: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to create Cognito User Pool: {e}")
            raise

    def deploy_gateway(self, cognito_config: Dict[str, str]) -> Dict[str, Any]:
        """
        Deploy AWS AgentCore Gateway with OAuth authorization.

        Args:
            cognito_config: Dictionary with Cognito configuration

        Returns:
            Dict with gateway_id, gateway_arn, endpoint_url
        """
        logger.info(f"Deploying AgentCore Gateway: {GATEWAY_NAME}")

        try:
            # Deploy gateway with OAuth authorizer
            response = self.bedrock_agentcore.create_gateway(
                name=GATEWAY_NAME,
                description='Gateway for landscaping business quote generator - Blue Belt Lab 1',
                # OAuth authorizer configuration
                authorizerConfiguration={
                    'type': 'COGNITO_USER_POOLS',
                    'cognitoUserPoolArn': cognito_config['user_pool_arn']
                },
                # Enable debugging for CloudWatch logs
                enableDebugging=True,
                # Enable semantic search
                enableSemanticSearch=True,
                # Tags for resource management
                tags={
                    'Environment': 'blue-belt-lab1',
                    'Lab': 'agentcore-gateway-multitarget',
                    'Purpose': 'training'
                }
            )

            gateway_id = response['gatewayIdentifier']
            gateway_arn = response['gatewayArn']
            endpoint_url = response.get('endpointUrl', 'N/A')

            logger.info(f"Gateway deployed successfully!")
            logger.info(f"Gateway ID: {gateway_id}")
            logger.info(f"Gateway ARN: {gateway_arn}")
            logger.info(f"Endpoint URL: {endpoint_url}")

            return {
                'gateway_id': gateway_id,
                'gateway_arn': gateway_arn,
                'endpoint_url': endpoint_url
            }

        except Exception as e:
            logger.error(f"Failed to deploy gateway: {e}")
            raise

    def save_configuration(self, cognito_config: Dict[str, str], gateway_config: Dict[str, Any]):
        """
        Save configuration to files for later use.

        Args:
            cognito_config: Cognito configuration
            gateway_config: Gateway configuration
        """
        config = {
            'cognito': cognito_config,
            'gateway': gateway_config,
            'region': self.region,
            'account_id': self.account_id
        }

        with open('gateway_config.json', 'w') as f:
            json.dump(config, f, indent=2)

        logger.info("Configuration saved to gateway_config.json")

        # Also save gateway ID to a simple text file for easy access
        with open('gateway_id.txt', 'w') as f:
            f.write(gateway_config['gateway_id'])

        logger.info("Gateway ID saved to gateway_id.txt")

    def deploy(self) -> Dict[str, Any]:
        """
        Main deployment orchestration.

        Returns:
            Complete deployment configuration
        """
        logger.info("="*60)
        logger.info("Starting AgentCore Gateway Deployment")
        logger.info("="*60)

        # Step 1: Create Cognito User Pool
        logger.info("\n[Step 1/3] Creating Cognito User Pool...")
        cognito_config = self.create_cognito_user_pool()

        # Step 2: Deploy Gateway
        logger.info("\n[Step 2/3] Deploying AgentCore Gateway...")
        gateway_config = self.deploy_gateway(cognito_config)

        # Step 3: Save Configuration
        logger.info("\n[Step 3/3] Saving Configuration...")
        self.save_configuration(cognito_config, gateway_config)

        logger.info("\n" + "="*60)
        logger.info("Deployment Complete!")
        logger.info("="*60)
        logger.info(f"\nNext Steps:")
        logger.info(f"1. Run: python configure_api_targets.py")
        logger.info(f"2. Run: python test_gateway.py")
        logger.info(f"\nGateway ID: {gateway_config['gateway_id']}")
        logger.info(f"Configuration: gateway_config.json")

        return {
            'cognito': cognito_config,
            'gateway': gateway_config
        }


def main():
    """Main entry point."""
    try:
        deployer = GatewayDeployer(region=AWS_REGION)
        config = deployer.deploy()

        print("\n✅ Deployment successful!")
        print(f"Gateway ID: {config['gateway']['gateway_id']}")
        return 0

    except Exception as e:
        logger.error(f"❌ Deployment failed: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
