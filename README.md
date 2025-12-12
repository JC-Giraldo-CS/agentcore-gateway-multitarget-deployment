# 🏗️ AgentCore Gateway: AI-Powered Construction Orchestrator

## 📋 Executive Summary
AgentCore Gateway is an advanced Serverless architecture that bridges the gap between legacy construction microservices and modern Generative AI.

Instead of a traditional rigid API Gateway, this project implements an Amazon Bedrock Agent as the central orchestrator. It uses semantic reasoning to interpret natural language intent (e.g., "Burst pipe in Sector 7") and dynamically routes execution to the appropriate backend service—whether it's an external ERP simulation (Zevbit) or internal legacy tools (Cost Calculators).

This solution demonstrates a Hybrid Architecture: combining a broad semantic understanding of domain-specific tools with a highly resilient, cached execution engine for critical path operations.

## 📐 Architecture Overview
The system follows a "Brain-Router-Tool" pattern:

**The Brain (Bedrock Agent):** Uses Claude 3 Sonnet to understand context, ambiguity, and extract parameters.

**The Bridge (AgentBridge Lambda):** A centralized dispatcher that translates AI intent into infrastructure calls.

**The Tools (Microservices):** Independent Lambda functions handling business logic with built-in resilience.

```mermaid
graph TD
    User((Construction Manager)) -->|Prompt: 'Report Incident'| Agent[🧠 Amazon Bedrock Agent]
    
    subgraph "Reasoning Layer (Lab 3/4)"
        Agent -->|Semantic Lookup| Schema[OpenAPI Schema]
        Schema -->|100+ Ghost Tools| Context[Semantic Validation]
        Schema -->|5 Active Tools| Execution[Action Group]
    end

    Agent -->|Invoke| Bridge[🔌 Agent Bridge Lambda]

    subgraph "Execution Layer (Lab 2)"
        Bridge -->|Route| Mock[🚨 Zevbit Mock]
        Bridge -->|Route| Calc[💰 Cost Calculator]
        Bridge -->|Route| Inv[📄 Invoice Generator]
    end

    subgraph "Resilience Layer"
        Calc -->|Read/Write| Cache[(⚡ DynamoDB Cache)]
    end
```

## 🚀 Key Features & Implementation

1. Resilience & Caching (Lab 2)

We prioritized operational efficiency and cost reduction.

**Strategy:** Instead of using expensive, always-on Redis clusters (ElastiCache), we implemented a Serverless Cache using DynamoDB with TTL.

**Mechanism:** A Python decorator (@cached_handler) intercepts requests.

**Cache Hit (🐇):** Returns stored responses in <50ms, bypassing compute.

**Cache Miss (🐢):** Executes logic and hydrates the cache asynchronously.

**Observability:** Custom structured logging enables visual tracing of cache performance in CloudWatch.

2. Hybrid Tool Discovery (Lab 3)

We addressed the "One Hundred Tools" challenge using a hybrid validation strategy:

Synthetic Catalog: We generated and indexed 100+ domain-specific tool definitions (e.g., Site Weather, Truck Routing, Permit Check) to stress-test the Agent's semantic search capabilities.

Active Deployment: We fully implemented the 5 critical business tools to ensure a functional MVP, while using the remaining 95 "Ghost Tools" as a dataset to validate the Agent's ability to distinguish correct tools amidst semantic noise.

3. "Agentic" Workflow (Lab 4 Integration)

Beyond simple function calling, the Agent manages the lifecycle of the request:

Ambiguity Resolution: If a user says "I have a problem", the Agent asks clarifying questions ("Is it safety-related? What is the severity?") before invoking the create_incident tool.

Context Switching: The Agent seamlessly transitions between contexts (e.g., reporting an incident -> calculating material costs for the repair) without losing session history.

## 🛠️ Technical Stack
| Component | Technology | Description |
| :--- | :--- | :--- |
| **Orchestrator** | Amazon Bedrock | Agent configured with Claude 3 Sonnet and "System Prompts" for construction context. |
| **Router** | AWS Lambda | `AgentBridge` handles the protocol translation between Bedrock's JSON format and downstream Lambdas. |
| **Database** | Amazon DynamoDB | Single-table design for storing Material Prices, Invoices, and Cache Entries (TTL enabled). |
| **IaC** | AWS SAM | Full infrastructure defined as code (`template.yaml`) for repeatable deployments. |
| **Language** | Python 3.9 | Modular code structure with shared libraries for resilience decorators. |

## 📂 Project Structure

```bash
.
├── stateless
│   ├── src
│   │   ├── agent_bridge.py        # The Router: Handles Bedrock 'requestBody'
│   │   ├── zevbit_mock_handler.py # The ERP Simulation (Incidents/Logs)
│   │   ├── use_cases              # Business Logic (Cost, Invoice, Schedule)
│   │   └── shared                 # Resilience Utils (@cached_handler)
│   └── template.yaml              # Infrastructure as Code
├── openapi-specs
│   └── agent_v1_schema.json       # The "Menu" of capabilities (Active + Synthetic)
└── README.md
```

## 🧪 Validated Scenarios (Demo Scripts)
The system has been validated against the following "Golden Path" scenarios:

**Scenario 1:** The Incident (Semantic Understanding)

Prompt: "A water pipe burst in Sector 4 and it's flooding the area." Result: Agent identifies this as a safety issue, requests severity details, and calls the ZevbitMock tool to generate an Incident ID (e.g., INC-7522).

**Scenario 2:** Legacy Integration (Routing)

Prompt: "Calculate the cost for 85 units of concrete_c20 to fix it." Result: Agent switches context and invokes the CostCalculator Lambda to return $10,200.00.

**Scenario 3:** Performance (Cache Hit)

Prompt: "Confirm that price again, please." Result: System returns the result instantly via DynamoDB Cache (observable in logs as ⚡ CACHE HIT), incurring zero compute cost for the calculation logic.