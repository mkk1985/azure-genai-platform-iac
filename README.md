# Azure GenAI Platform Infrastructure

[![CI](https://github.com/mkk1985/azure-genai-platform-iac/actions/workflows/validate.yml/badge.svg)](https://github.com/mkk1985/azure-genai-platform-iac/actions/workflows/validate.yml)

**Kalyan Maruvada | Azure Cloud Architecture, DevSecOps & AI Platform Leadership**

Independent, deployment-oriented Bicep sandbox for hosting AI workloads. Provisions Azure Container Apps (no application ingress), a user-assigned managed identity, Log Analytics, RBAC-enabled Key Vault, HTTPS-only Storage with Shared Key disabled, and optional Search and Azure OpenAI accounts. Model deployments, index creation, verified end-user auth, private networks, production DR and registry authentication are separate work.

```mermaid
flowchart LR
  G[GitHub Actions protected sandbox] -->|OIDC token| E[Microsoft Entra ID]
  E -->|Azure token to runner| A[ARM what-if]
  A --> B[Bicep resource-group scope]
  B --> C[Container Apps, no ingress]
  C --> M[Managed identity]
  M -->|Optional read RBAC| K[Key Vault / Blob]
  M -->|Optional AI RBAC| O[Azure OpenAI / AI Search]
  C --> L[Log Analytics]
```

## Validate locally

```bash
python3 -m unittest discover -s tests -v
az bicep install
az bicep build --file infra/main.bicep --stdout > /tmp/portfolio-arm.json
```

Static tests check intended security properties; Bicep compilation is a separate gate. No Azure resources are created by either test. See Actions workflow for automatic build and static tests.

## Preview a dedicated sandbox

Azure CLI, a dedicated resource group, registered resource providers, suitable region/quotas and permission to deploy the listed resources are prerequisites. Assign only necessary permissions; role assignment creation additionally needs an appropriate, scoped role-assignment permission. The sample parameter file includes a public Microsoft demo image; substitute a reviewed image (prefer a digest). The default Azure AI module is OFF because Search incurs cost. Container Apps, Storage, Log Analytics and Key Vault can also incur costs. Key Vault purge protection affects teardown.

```bash
az login
az account show
az deployment group what-if --resource-group <sandbox-rg> --template-file infra/main.bicep --parameters @infra/parameters.example.json
```

Review what-if results, costs, data-location policy and role assignments. Only after explicit approval, run the equivalent `az deployment group create` command against the dedicated sandbox. Do not use any real customer data. Teardown the sandbox only after confirming resource ownership and key-vault retention implications. Turning an optional module or role assignment off in an incremental ARM deployment does not delete previously created resources; review and remove them deliberately.

## Configure GitHub OIDC for the preview workflow

Create an Entra application or user-assigned deployment identity distinct from the application runtime identity. Configure a federated credential trusting GitHub's issuer and exact sandbox environment subject. Protect the environment and restrict deploying branches to main. Set environment variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RG`. The manually triggered workflow has `id-token: write` and only runs **what-if**, never deployment. What-if typically requires deployment-level permissions; scope the federated deployment identity to the sandbox resource group and do not grant broad subscription access. No reusable Azure client secret is required.

## Integrate the companion RAG prototype

Build and publish a reviewed image from the RAG repository's Dockerfile to a registry accessible to Container Apps. Supply its image reference as `appImage`. The bundled HTTP demo is public synthetic data only, and this template deliberately does not enable ingress. If enabling the optional Azure AI resources, separately deploy a supported model, bootstrap the synthetic Search index with an administrative identity, and provide connection settings for the Azure CLI adapter; the sample Container Apps HTTP endpoint intentionally stays in local extractive mode.

## Production gaps (explicit)

This is not a production landing zone. The baseline data service endpoints use public networking with keyless authentication, not private endpoints; no real tenant isolation, Entra-authenticated ingress, network egress policy, availability zone/region design, AI quota or private registry pull is implemented. Before production, establish VNet/private DNS/endpoints, Entra-validated API Management ingress, managed identity data access, approved model deployments, evaluation gates, budget limits and disaster-recovery exercises. See [platform design](docs/platform-design.md) and [adoption plan](docs/adoption-plan.md).

## Automated release evaluations

The automated release gate runs `python -m evals.run` against static controls and then `python -m evals.run --arm-template /tmp/portfolio-arm.json` against compiled infrastructure when Bicep is available. See [platform guardrail evaluation](evals/README.md).

See [validation status](VALIDATION.md) for the executed baseline and limitations.
