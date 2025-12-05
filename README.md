# 🛡️ AgentCore Gateway - Lab 1 Implementation

## 📋 Overview
This project implements a secure, intelligent, and observable GenAI Gateway using Amazon Bedrock Agents. It orchestrates interactions between a Large Language Model (Claude 3 Sonnet) and a hybrid set of mock and real-world APIs, enforcing strict governance and privacy guardrails.

## 🏗️ Architecture

**Brain:** Amazon Bedrock (Claude 3 Sonnet).

**Gateway:** AWS Lambda-free architecture using RETURN_CONTROL orchestration.

**Security:**

**IAM Roles:** Least Privilege access to Secrets Manager and Bedrock.

**Guardrails:** OpenAPI Specification filtering (Backend-for-Frontend pattern).

**Observability:** CloudWatch Logs with automated PII Redaction (Email/Phone/CC).

## ✨ Key Features Implemented
### 1. Hybrid Connectivity (Real & Mock) 🌍

The agent intelligently routes requests based on the nature of the tool:

Live Internet: Fetches real-time weather (wttr.in) and calculates driving routes (OSRM).

Secure Mocks: Simulates sensitive business logic (Permits, Pricing) without exposing production backends.

### 2. Cognitive Governance 🛡️

Attack Surface Reduction: Dangerous operations (DELETE) exist in the backend API but are stripped from the Agent's OpenAPI spec.

Validation: Verified that the Agent refuses destructive prompts and defaults to "Read-Only" safe actions.

### 3. Privacy & Compliance 👁️

Data Protection: Native CloudWatch policies automatically detect and mask sensitive data.

Evidence: Logs show <REDACTED> or *** for PII before storage.

### 4. Semantic Intelligence 🧠

Vector Search: Enabled Bedrock's semantic search to map vague intents (e.g., "Pave driveway") to specific tools (/pricing for Pavers) without keyword matching.

## 🚀 How to Run the Demo
### Deploy Infrastructure:

```bash
python infra_scripts/deploy_mocks.py       # Deploys backend API
python infra_scripts/deploy_gateway.py     # Deploys Bedrock Agent
```

### Configure Security & Logs:

```bash
python infra_scripts/create_security_infra.py
python infra_scripts/configure_logging.py
python infra_scripts/enable_logging_switch.py