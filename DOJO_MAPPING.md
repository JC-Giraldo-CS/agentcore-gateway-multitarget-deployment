# DOJO MAPPING - Lab 1: AgentCore Gateway Multi-Target Integration

**AI Dojo - Blue Belt**
**Lab**: 1 of 3
**Duration**: 3-4 days
**Complexity**: Advanced
**User Stories**: 6

---

## Table of Contents
1. [Lab Overview](#lab-overview)
2. [Business Context](#business-context)
3. [Technical Architecture](#technical-architecture)
4. [Pass Criteria](#pass-criteria)
5. [User Stories](#user-stories)
6. [Implementation Guide](#implementation-guide)
7. [Testing Requirements](#testing-requirements)
8. [Troubleshooting](#troubleshooting)

---

## Lab Overview

### Purpose
This lab teaches students to deploy and configure AWS AgentCore Gateway as the primary interface for agent-tool interactions. Students learn what native gateway features provide vs. what requires custom implementation, and integrate 5 external APIs as gateway targets.

### Key Learning Outcomes
By the end of this lab, students will:
- Deploy AWS AgentCore Gateway with OAuth authorization
- Configure multiple API Gateway REST APIs as targets
- Understand OpenAPI 3.x requirements for gateway integration
- Enable and use gateway's built-in semantic tool search
- Implement selective tool exposure (with or without `toolFilters`)
- Configure CloudWatch logging with PII redaction

### What AgentCore Gateway Provides (No Custom Code Needed)
- **OAuth 2.0 Authorization**: Built-in Cognito integration
- **Credential Management**: Automatic rotation via Secrets Manager
- **OpenAPI Translation**: Automatic conversion to MCP tools
- **Rate Limiting**: Built-in retry logic with exponential backoff
- **Semantic Search**: Native tool discovery using Bedrock embeddings
- **Audit Logging**: Automatic CloudWatch integration

### What Students Must Build
- Gateway deployment scripts
- OpenAPI 3.x specifications for 5 APIs
- Tool filter configurations (or filtered OpenAPI specs)
- Test automation suite
- PII redaction logic (if needed beyond gateway defaults)

---

## Business Context

### Problem Statement
Modern agentic applications need to integrate with dozens of external APIs. Traditional approaches require:
- Custom OAuth implementations per API (days of work)
- Manual credential rotation (security risk)
- Custom MCP server implementations (weeks of maintenance)
- Separate rate limiting and retry logic per API
- Custom tool discovery mechanisms

This results in **1 day integration time per API** and high maintenance burden.

### Solution: AWS AgentCore Gateway
AgentCore Gateway provides a unified interface that:
- Reduces API integration time from **1 day → <1 hour** (96% reduction)
- Eliminates custom OAuth/credential management code
- Provides automatic MCP translation
- Includes built-in semantic search at scale

### Real-World Application
Students build a landscaping business quote generator that needs:
1. **Weather API** - plan work around rain/snow
2. **Google Maps API** - calculate drive times
3. **Supplier Pricing API** - get real-time material costs
4. **Permit Status API** - check municipal approvals
5. **Equipment Rental API** - check availability

All integrated through a single AgentCore Gateway endpoint.

---

## Technical Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     External APIs                            │
├─────────────────────────────────────────────────────────────┤
│  Weather  │  Maps  │  Supplier  │  Permit  │  Equipment     │
│    API    │  API   │  Pricing   │  Status  │   Rental       │
└─────┬───────┴────┬─────┴────┬──────┴───┬──────┴────┬────────┘
      │            │          │          │           │
      │  OpenAPI   │ OpenAPI  │ OpenAPI  │ OpenAPI   │ OpenAPI
      │  3.x Spec  │ 3.x Spec │ 3.x Spec │ 3.x Spec  │ 3.x Spec
      │            │          │          │           │
      └────────────┴──────────┴──────────┴───────────┘
                            │
                ┌───────────▼──────────────┐
                │                          │
                │  AWS AgentCore Gateway   │
                │                          │
                ├──────────────────────────┤
                │ ┌──────────────────────┐ │
                │ │  OAuth Authorizer    │ │
                │ │  (Cognito)           │ │
                │ └──────────────────────┘ │
                │ ┌──────────────────────┐ │
                │ │  Credential Provider │ │
                │ │  (Secrets Manager)   │ │
                │ └──────────────────────┘ │
                │ ┌──────────────────────┐ │
                │ │  API Gateway Targets │ │
                │ │  (5 REST APIs)       │ │
                │ └──────────────────────┘ │
                │ ┌──────────────────────┐ │
                │ │  Tool Filters        │ │
                │ │  (Selective Exposure)│ │
                │ └──────────────────────┘ │
                │ ┌──────────────────────┐ │
                │ │  Semantic Search     │ │
                │ │  (x_amz_...search)   │ │
                │ └──────────────────────┘ │
                │ ┌──────────────────────┐ │
                │ │  CloudWatch Logs     │ │
                │ │  (Audit Trail)       │ │
                │ └──────────────────────┘ │
                └────────────┬─────────────┘
                             │
                   ┌─────────▼──────────┐
                   │  MCP Tool Interface │
                   │  for Agents         │
                   └─────────────────────┘
```

### Component Details

#### 1. OAuth Authorizer (Cognito)
- **Purpose**: Validate inbound requests
- **Configuration**: Created during gateway deployment
- **Token Format**: JWT with scopes
- **Automatic Features**: Signature validation, expiry checking

#### 2. Credential Provider (Secrets Manager)
- **Purpose**: Manage outbound API credentials
- **Configuration**: Per-target configuration
- **Automatic Features**: Credential rotation, caching
- **Supported Auth**: OAuth, API keys, IAM

#### 3. API Gateway Targets
- **Purpose**: Route requests to external APIs
- **Configuration**: OpenAPI 3.x spec per API
- **Automatic Features**: MCP translation, rate limiting
- **Requirements**: `operationId` for each operation

#### 4. Tool Filters
- **Purpose**: Selective operation exposure
- **Status**: ⚠️ SDK documentation unclear
- **Primary Approach**: `toolFilters` parameter (needs verification)
- **Fallback Approach**: Filtered OpenAPI specs (guaranteed to work)

#### 5. Semantic Search
- **Purpose**: Natural language tool discovery
- **Configuration**: Enabled at gateway creation
- **Tool Name**: `x_amz_bedrock_agentcore_search`
- **Backend**: Bedrock Titan Embeddings (automatic)

#### 6. CloudWatch Logs
- **Purpose**: Audit trail and debugging
- **Configuration**: Debugging enabled during creation
- **Log Format**: JSON with trace IDs
- **Custom Required**: PII redaction logic

---

## Pass Criteria

### Correctness (40 points)
- [ ] Gateway deployed successfully with OAuth authorizer
- [ ] All 5 API targets configured and operational
- [ ] 15 tools accessible via MCP interface (3 per API)
- [ ] Tool filters implemented (via parameter or filtered specs)
- [ ] Semantic search returns relevant tools for test queries

### Security (30 points)
- [ ] OAuth validation: valid tokens accepted, invalid rejected
- [ ] Credentials stored in Secrets Manager (zero hardcoded secrets)
- [ ] PII redacted from CloudWatch logs (SSN, credit cards, API keys)
- [ ] Non-filtered operations blocked (403 Forbidden)
- [ ] Cross-origin requests properly handled

### Performance (20 points)
- [ ] P95 latency <2s for tool invocation across all 5 APIs
- [ ] Semantic search P95 latency <500ms for 50 queries
- [ ] Gateway handles 1000 concurrent requests without errors
- [ ] Cache hit rate (if implemented) ≥40% after 100 requests

### Error Handling (10 points)
- [ ] 401 (Unauthorized) - invalid JWT returns proper error
- [ ] 404 (Not Found) - missing resource returns descriptive error
- [ ] 429 (Too Many Requests) - triggers automatic retry with backoff
- [ ] 503 (Service Unavailable) - API down returns error with details

**Total**: 100 points
**Pass Threshold**: ≥70 points

---

## User Stories

### Story 1.1: Deploy AgentCore Gateway with OAuth Authorization
**Story Points**: 5
**Priority**: P0 (Blocker)

**Acceptance Criteria**:
- Gateway created using boto3 SDK (`create_gateway()`)
- Cognito user pool configured as OAuth authorizer
- Secrets Manager credential provider configured
- Gateway endpoint returns MCP protocol response
- Valid OAuth token grants access, invalid returns 401

**Implementation Steps**:
1. Create Cognito user pool with app client
2. Configure OAuth scopes: `tools:invoke`, `tools:*`
3. Deploy gateway with `gatewayConfig` including OAuth authorizer
4. Test MCP endpoint with valid/invalid JWT tokens
5. Document gateway ARN and endpoint URL

**Files**: `deploy_gateway.py`, `gateway_config.json`

---

### Story 1.2: Configure 5 API Gateway Targets with OpenAPI Specs
**Story Points**: 8
**Priority**: P0 (Blocker)

**Acceptance Criteria**:
- 5 OpenAPI 3.x specs created (Weather, Maps, Supplier, Permit, Equipment)
- Each spec has valid `operationId` for all operations
- All specs use `application/json` content type
- Each API added as gateway target via `create_gateway_target()`
- All 15+ operations callable via gateway MCP interface

**Implementation Steps**:
1. Create OpenAPI specs for each API (see `openapi-specs/` folder)
2. Validate specs with `openapi-spec-validator`
3. For each API, call `create_gateway_target()` with:
   - `targetConfiguration` pointing to OpenAPI spec
   - `credentialProviderConfigurations` for auth
4. Test each operation via gateway
5. Verify MCP tool list includes all operations

**Files**: `configure_api_targets.py`, `openapi-specs/*.yaml`

**OpenAPI Requirements**:
```yaml
openapi: 3.0.0
info:
  title: Weather API
  version: 1.0.0
servers:
  - url: https://api.weather.gov
paths:
  /forecast:
    get:
      operationId: get_weather_forecast_7day  # Required!
      description: "Get 7-day forecast for location"
      parameters:
        - name: location
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Successful response
          content:
            application/json:  # Required!
              schema:
                type: object
```

---

### Story 1.3: Enable Gateway Debugging and Audit Logging
**Story Points**: 3
**Priority**: P1

**Acceptance Criteria**:
- Gateway debugging enabled during creation
- CloudWatch log group created for gateway
- Logs include: timestamp, trace_id, user, tool, parameters, response, latency, status
- PII redaction implemented (SSN, credit cards, API keys)
- Logs queryable by user, tool, date range
- CloudWatch dashboard shows: calls per tool, error rate, P95 latency

**Implementation Steps**:
1. Enable debugging: `enable_debugging=True` in `create_gateway()`
2. Create CloudWatch log group: `/aws/bedrock-agentcore/gateway/{gateway_id}`
3. Implement PII redaction via Lambda log processor or subscription filter
4. Create CloudWatch dashboard with metrics
5. Test log queries via CloudWatch Insights

**Files**: `configure_logging.py`, `pii_redaction.py`

---

### Story 1.4: Configure Selective Tool Exposure (API Filtering)
**Story Points**: 5
**Priority**: P1

**⚠️ IMPORTANT**: `toolFilters` parameter not clearly documented in boto3 v1.40.0. Use fallback approach if unavailable.

**Acceptance Criteria**:
- Only 3 operations per API exposed (15 total, not all)
- Agent tool list shows only filtered operations
- Non-filtered operations return 403/404
- Tool names/descriptions customized via overrides (optional)

**Implementation Approaches**:

**Primary (if toolFilters available)**:
```python
target_config = {
    "toolFilters": [
        {"filterPath": "/forecast", "methods": ["GET"]},
        {"filterPath": "/alerts", "methods": ["GET"]}
    ]
}
```

**Fallback (guaranteed to work)**:
Create filtered OpenAPI spec with only desired operations:
```yaml
# weather_api_filtered.yaml
openapi: 3.0.0
paths:
  /forecast:  # Only include this operation
    get:
      operationId: get_weather_forecast_7day
  /alerts:    # And this one
    get:
      operationId: get_weather_alerts
  # Omit all other operations
```

**Files**: `configure_tool_filters.py`, `openapi-specs/*_filtered.yaml`

---

### Story 1.5: Configure Semantic Tool Search
**Story Points**: 3
**Priority**: P1

**Acceptance Criteria**:
- Semantic search enabled on gateway creation
- Gateway automatically indexes all 15 tool descriptions
- `x_amz_bedrock_agentcore_search` tool available
- Test queries return relevant tools
- P95 latency <500ms for semantic search

**Test Queries**:
1. "How much will pavers cost?" → returns `get_material_price`
2. "Check weather next week" → returns `get_weather_forecast_7day`
3. "Calculate drive time" → returns distance/routing tools
4. "Find equipment availability" → returns `check_equipment_availability`
5. "Check permit status" → returns `check_permit_status`

**Implementation Steps**:
1. Enable semantic search: `enable_semantic_search=True` in `create_gateway()`
2. Verify search tool appears in gateway tool list
3. Run test queries via `x_amz_bedrock_agentcore_search`
4. Measure precision: ≥80% relevant results in top 5
5. Measure latency: P95 <500ms

**Files**: `configure_semantic_search.py`, `test_semantic_search.py`

---

### Story 1.6: Validate Pass Criteria with Automated Tests
**Story Points**: 5
**Priority**: P0 (Blocker for completion)

**Acceptance Criteria**:
- Automated test suite covers all pass criteria
- Tests run via `pytest`
- Pass criteria report generated
- All tests pass → Lab 1 complete

**Test Categories**:
1. **Correctness Tests**: Gateway deployment, targets, tools, filters, search
2. **Security Tests**: OAuth validation, credential storage, PII redaction
3. **Performance Tests**: Latency benchmarks, load tests
4. **Error Handling Tests**: 401, 404, 429, 503 responses

**Files**: `test_gateway.py`, `tests/test_*.py`

---

## Implementation Guide

### Phase 1: Gateway Deployment (Day 1)

#### Step 1: Create Cognito User Pool
```python
import boto3

cognito = boto3.client('cognito-idp', region_name='us-east-1')

# Create user pool
response = cognito.create_user_pool(
    PoolName='agentcore-gateway-userpool',
    Policies={
        'PasswordPolicy': {
            'MinimumLength': 8,
            'RequireUppercase': True,
            'RequireLowercase': True,
            'RequireNumbers': True,
            'RequireSymbols': True
        }
    }
)

user_pool_id = response['UserPool']['Id']

# Create app client with OAuth scopes
app_client_response = cognito.create_user_pool_client(
    UserPoolId=user_pool_id,
    ClientName='gateway-client',
    GenerateSecret=True,
    AllowedOAuthFlows=['client_credentials'],
    AllowedOAuthScopes=['tools/invoke', 'tools/*'],
    AllowedOAuthFlowsUserPoolClient=True
)
```

#### Step 2: Deploy AgentCore Gateway
```python
import boto3

bedrock_agentcore = boto3.client('bedrock-agentcore-control', region_name='us-east-1')

response = bedrock_agentcore.create_gateway(
    name='landscaping-quote-gateway',
    description='Gateway for landscaping business quote generator',
    # OAuth authorizer configuration
    authorizerConfiguration={
        'type': 'COGNITO_USER_POOLS',
        'cognitoUserPoolArn': f'arn:aws:cognito-idp:us-east-1:{account_id}:userpool/{user_pool_id}'
    },
    # Enable debugging and semantic search
    enableDebugging=True,
    enableSemanticSearch=True,
    tags={
        'Environment': 'blue-belt-lab1',
        'Lab': 'agentcore-gateway-multitarget',
        'Student': 'your-name'
    }
)

gateway_id = response['gatewayIdentifier']
gateway_arn = response['gatewayArn']
```

### Phase 2: API Target Configuration (Day 2)

#### Step 1: Create OpenAPI Specifications
See `openapi-specs/` folder for templates.

#### Step 2: Add Targets to Gateway
```python
# Example: Weather API target
response = bedrock_agentcore.create_gateway_target(
    gatewayIdentifier=gateway_id,
    name='weather-api-target',
    description='National Weather Service API',
    targetConfiguration={
        'openApiSchema': {
            's3Location': {
                'uri': f's3://{bucket_name}/openapi-specs/weather_api.yaml'
            }
        }
    },
    credentialProviderConfigurations=[
        {
            'credentialProviderType': 'NO_AUTH'  # Weather.gov is free, no auth
        }
    ]
)
```

### Phase 3: Testing and Validation (Day 3-4)

#### Run Test Suite
```bash
pytest tests/ -v --cov=. --cov-report=html
```

#### Manual Testing
```python
# Test gateway tool list
tools = bedrock_agentcore.list_gateway_tools(gatewayIdentifier=gateway_id)
print(f"Found {len(tools['tools'])} tools")

# Test semantic search
search_response = bedrock_agentcore.search_gateway_tools(
    gatewayIdentifier=gateway_id,
    query="How much will pavers cost?",
    topK=5
)
```

---

## Testing Requirements

### Unit Tests
- Gateway deployment configuration
- OpenAPI spec validation
- OAuth token generation
- PII redaction logic

### Integration Tests
- Gateway creation with AWS services
- Target registration with real APIs
- OAuth flow with Cognito
- CloudWatch log writing

### Performance Tests
- Tool invocation latency (P95 <2s)
- Semantic search latency (P95 <500ms)
- Concurrent requests (1000 requests)
- Cache performance (if implemented)

### Security Tests
- OAuth validation (valid/invalid tokens)
- Credential storage (Secrets Manager)
- PII redaction verification
- Access control (filtered operations)

---

## Troubleshooting

### Issue: Gateway deployment fails
**Symptoms**: `create_gateway()` returns error
**Causes**:
- Insufficient IAM permissions
- Cognito user pool misconfigured
- Invalid authorizer configuration

**Solutions**:
1. Verify IAM permissions: `bedrock-agentcore:CreateGateway`
2. Check Cognito user pool exists and has correct ARN
3. Validate authorizer configuration matches Cognito setup
4. Review CloudTrail logs for detailed error

### Issue: API targets not appearing in tool list
**Symptoms**: `list_gateway_tools()` returns empty or incomplete
**Causes**:
- OpenAPI spec invalid (not 3.0/3.1)
- Missing `operationId` fields
- Incorrect content type (not `application/json`)
- Target creation failed silently

**Solutions**:
1. Validate OpenAPI spec: `openapi-spec-validator spec.yaml`
2. Ensure all operations have unique `operationId`
3. Verify `application/json` in responses
4. Check target status: `describe_gateway_target()`

### Issue: `toolFilters` parameter not found
**Symptoms**: boto3 raises `ParamValidationError`
**Causes**:
- boto3 version outdated
- Parameter nested incorrectly
- Feature not yet in SDK

**Solutions**:
1. Update boto3: `pip install --upgrade boto3`
2. Try nesting inside `targetConfiguration`
3. Use fallback: filtered OpenAPI specs
4. Document findings for team

### Issue: Semantic search returns irrelevant tools
**Symptoms**: Search results don't match query intent
**Causes**:
- Tool descriptions too generic
- Embeddings not yet indexed
- Query too vague

**Solutions**:
1. Improve tool descriptions in OpenAPI specs
2. Wait for indexing (can take 5-10 minutes)
3. Use more specific queries
4. Check tool count: should be 15+

---

**Lab 1 DOJO_MAPPING.md**
**Version**: 1.0
**Last Updated**: December 2, 2025
**Next**: See README.md for quick start
