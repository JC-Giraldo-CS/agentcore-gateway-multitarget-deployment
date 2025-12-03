# Lab 1: AgentCore Gateway Multi-Target Integration

**AI Dojo - Blue Belt (Weeks 6-7)**
**Repository**: `agentcore-gateway-multitarget-deployment`
**Duration**: 3-4 days
**Stories**: 6

## Overview

Learn to deploy AWS AgentCore Gateway and integrate multiple target types (API Gateway REST APIs, Lambda functions, MCP servers). The gateway provides built-in OAuth authorization, OpenAPI-to-MCP translation, and semantic tool search, eliminating the need for custom parsing, credential management, and rate limiting code.

## Learning Objectives

- Deploy AWS AgentCore Gateway with OAuth authorization
- Configure API Gateway REST APIs as gateway targets
- Use tool filters and overrides for selective exposure
- Enable and test built-in semantic tool search
- Understand what the gateway provides vs. custom implementation

## Lab Architecture

```
External APIs (Weather, Maps, Pricing, Permit, Equipment)
  ↓
AgentCore Gateway
  ├─ OAuth Authorizer (Cognito) → validates inbound requests
  ├─ Credential Provider (Secrets Manager) → manages outbound auth
  ├─ API Gateway Targets (5 REST APIs)
  ├─ Tool Filters → selective operation exposure
  ├─ Semantic Search (`x_amz_bedrock_agentcore_search`)
  └─ CloudWatch Logs → audit trail
  ↓
MCP Tool Interface for Agents
```

## What AgentCore Gateway Provides (Eliminates Custom Code)

- ✅ OAuth 2.0 client credentials flow (built-in)
- ✅ Automatic credential rotation via Secrets Manager
- ✅ OpenAPI → MCP translation
- ✅ Rate limiting and retry logic
- ✅ Request/response logging to CloudWatch
- ✅ Semantic tool search

## Prerequisites

- AWS Account with appropriate permissions
- Python 3.9+
- boto3 SDK
- AWS CLI configured
- Basic understanding of OpenAPI 3.x specifications

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

```bash
aws configure
# Ensure you have permissions for:
# - bedrock-agentcore:*
# - cognito-idp:*
# - secretsmanager:*
# - apigateway:*
# - cloudwatch:*
```

### 3. Deploy AgentCore Gateway

```bash
python deploy_gateway.py
```

### 4. Configure API Targets

```bash
python configure_api_targets.py
```

### 5. Test Gateway

```bash
python test_gateway.py
```

## Repository Structure

```
agentcore-gateway-multitarget-deployment/
├── README.md                          # This file
├── DOJO_MAPPING.md                    # Comprehensive lab documentation
├── requirements.txt                   # Python dependencies
├── .gitignore                         # Git ignore rules
├── gateway_config.json                # Gateway configuration template
├── deploy_gateway.py                  # Story 1.1: Deploy gateway with OAuth
├── configure_api_targets.py           # Story 1.2: Add 5 API targets
├── configure_logging.py               # Story 1.3: Enable debugging and logging
├── configure_tool_filters.py          # Story 1.4: Configure selective exposure
├── configure_semantic_search.py       # Story 1.5: Enable semantic search
├── test_gateway.py                    # Story 1.6: Automated tests
├── openapi-specs/                     # OpenAPI 3.x specifications
│   ├── weather_api.yaml
│   ├── maps_api.yaml
│   ├── supplier_pricing_api.yaml
│   ├── permit_status_api.yaml
│   └── equipment_rental_api.yaml
├── tests/                             # Test suite
│   ├── test_gateway_deployment.py
│   ├── test_targets.py
│   ├── test_oauth.py
│   ├── test_semantic_search.py
│   └── test_pass_criteria.py
├── docs/                              # Additional documentation
│   ├── architecture.md
│   ├── troubleshooting.md
│   └── api_integration_guide.md
└── examples/                          # Example code
    ├── invoke_gateway_tool.py
    └── query_semantic_search.py
```

## User Stories (6 Total)

### Story 1.1: Deploy AgentCore Gateway with OAuth Authorization
Deploy gateway using AWS Console or SDK with Cognito OAuth authorizer and Secrets Manager credential provider.

### Story 1.2: Configure 5 API Gateway Targets with OpenAPI Specs
Add Weather, Maps, Supplier Pricing, Permit Status, and Equipment Rental APIs as gateway targets.

### Story 1.3: Enable Gateway Debugging and Audit Logging
Configure CloudWatch Logs for request/response logging with PII redaction.

### Story 1.4: Configure Selective Tool Exposure (API Filtering)
⚠️ **Note**: `toolFilters` parameter availability needs verification in boto3 SDK. Fallback: Use filtered OpenAPI specs.

### Story 1.5: Configure Semantic Tool Search
Enable gateway's built-in semantic search using `x_amz_bedrock_agentcore_search` tool.

### Story 1.6: Validate Pass Criteria with Automated Tests
Run comprehensive test suite validating correctness, security, performance, and error handling.

## Pass Criteria

**Correctness**:
- Gateway deployed with OAuth authorizer
- All 5 API targets configured and callable
- 15 tools accessible via MCP interface
- Tool filters working (non-filtered operations blocked)
- Semantic search returns relevant tools

**Security**:
- OAuth validation (valid token accepted, invalid rejected)
- Credentials stored in Secrets Manager (not hardcoded)
- PII redaction in CloudWatch logs

**Performance**:
- P95 latency <2s for tool invocation
- Semantic search P95 latency <500ms
- Gateway handles 1000 concurrent requests (load test)

**Error Handling**:
- 401 (invalid auth) handled correctly
- 404 (resource not found) handled correctly
- 429 (rate limit) triggers retry logic
- 503 (API down) returns error with details

## Troubleshooting

### Gateway deployment fails
- Check IAM permissions for `bedrock-agentcore:CreateGateway`
- Verify Cognito user pool exists
- Ensure Secrets Manager is accessible

### API targets not appearing
- Verify OpenAPI spec is valid (3.0 or 3.1, not Swagger 2.0)
- Check all operations have unique `operationId`
- Ensure `application/json` content type is used

### Semantic search not working
- Verify semantic search was enabled during gateway creation
- Check that tools have descriptive names and descriptions
- Test with `x_amz_bedrock_agentcore_search` tool

## Resources

- [AWS AgentCore Gateway Documentation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-core-concepts.html)
- [OpenAPI 3.x Specification](https://swagger.io/specification/)
- [AWS AgentCore Samples](https://github.com/awslabs/amazon-bedrock-agentcore-samples)
- [Blue Belt User Stories](../BLUE_BELT_USER_STORIES.md)

## Support

For issues or questions:
- Check [DOJO_MAPPING.md](./DOJO_MAPPING.md) for detailed guidance
- Review [troubleshooting.md](./docs/troubleshooting.md)
- Contact AI Dojo instructors

## License

MIT License - See [LICENSE](./LICENSE)

---

**AI Dojo Blue Belt - Lab 1**
**Version**: 1.0
**Last Updated**: December 2, 2025
