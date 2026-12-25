# Proposed enterprise GenAI target architecture

This target is a design, not the as-deployed sandbox. The Bicep baseline provisions only the declared lab components.

```mermaid
flowchart TB
  U[Employees / service users] -->|Entra access token| G[API Management + authorized ingress]
  G --> O[Container Apps / LangGraph orchestrator]
  O -->|Managed identity| M[Governed model route / Azure OpenAI]
  O -->|Entitlement filtered retrieval| S[Azure AI Search]
  O --> C[Cosmos DB session state]
  O --> P[Approved read-only tools / Snowflake APIs]
  O --> H{Human approval for sensitive action}
  H --> W[Separate constrained action API]
  K[Key Vault, policy, private network] -. controls .-> O
  L[Azure Monitor / quality & cost] -. traces .-> O
```

| Layer | Architectural decision |
|---|---|
| Identity | User access token validated at ingress; workload managed identity for service calls; separate OIDC deployment identity |
| Orchestration | Container Apps for custom code and scaling; Foundry Agent Service is an alternative when managed agent lifecycle fits |
| Retrieval | Azure AI Search hybrid retrieval for text; graph storage when relationships are core; entitlement filtering before model |
| Models | Azure OpenAI deployment chosen through governance; APIM model policy limits token usage per client; benchmark model choice and fallback |
| Data | Approved, scoped integrations and curated indexing; Snowflake remains a system of record where appropriate |
| Controls | Private endpoints/network isolation where supported; egress policy; audit trail; evaluation and approval gates |

Reference docs: [Foundry baseline](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/architecture/baseline-microsoft-foundry-chat), [Container Apps networking](https://learn.microsoft.com/en-us/azure/container-apps/custom-virtual-networks), [managed identity](https://learn.microsoft.com/en-us/azure/container-apps/managed-identity), [APIM AI gateway](https://learn.microsoft.com/en-us/azure/api-management/genai-gateway-capabilities), [OIDC in Azure](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure).
