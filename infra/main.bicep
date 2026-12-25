targetScope = 'resourceGroup'

@description('Use 3-10 lowercase letters/digits; globally unique names are derived from this prefix.')
@minLength(3)
@maxLength(10)
param prefix string

param location string = resourceGroup().location

@description('Public container image or digest; for private registries configure authenticated pulls separately.')
param appImage string

@description('Optional billable Search and Azure OpenAI accounts; no model deployment is created.')
param enableAiServices bool = false

@description('Only enable if the application actually needs Blob and Key Vault read access.')
param grantDataAccess bool = false

var suffix = uniqueString(resourceGroup().id, prefix)
var storageName = '${prefix}${suffix}'
var kvName = '${prefix}-kv-${substring(suffix, 0, 6)}'
var appName = '${prefix}-copilot'
var blobReader = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')
var vaultUser = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${prefix}-runtime'
  location: location
}

resource logs 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: '${prefix}-logs-${substring(suffix, 0, 6)}'
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: '${prefix}-environment'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    publicNetworkAccess: 'Enabled'
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource evidence 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'synthetic-evidence'
  properties: {
    publicAccess: 'None'
  }
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    accessPolicies: []
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled'
  }
}

resource evidenceRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (grantDataAccess) {
  name: guid(evidence.id, identity.id, blobReader)
  scope: evidence
  properties: {
    roleDefinitionId: blobReader
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource vaultRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (grantDataAccess) {
  name: guid(vault.id, identity.id, vaultUser)
  scope: vault
  properties: {
    roleDefinitionId: vaultUser
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: appName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      // Ingress deliberately omitted: no HTTP endpoint is published by this lab.
    }
    template: {
      containers: [
        {
          name: 'copilot'
          image: appImage
          env: [
            {
              name: 'AZURE_CLIENT_ID'
              value: identity.properties.clientId
            }
            {
              name: 'AZURE_AUTH_MODE'
              value: 'managed_identity'
            }
            {
              name: 'AZURE_STORAGE_ACCOUNT'
              value: storage.name
            }
            {
              name: 'KEY_VAULT_URI'
              value: vault.properties.vaultUri
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

module ai 'modules/ai.bicep' = if (enableAiServices) {
  name: 'ai-services'
  params: {
    prefix: prefix
    suffix: suffix
    location: location
    principalId: identity.properties.principalId
    identityId: identity.id
  }
}

output containerAppName string = app.name
output managedIdentityClientId string = identity.properties.clientId
output storageAccountName string = storage.name
output keyVaultUri string = vault.properties.vaultUri
output aiServicesEnabled bool = enableAiServices
