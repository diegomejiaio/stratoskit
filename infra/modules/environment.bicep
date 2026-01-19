// ============================================================================
// ENVIRONMENT RESOURCES - Per-environment resources
// ============================================================================
// These resources are deployed FOR EACH environment (dev, staging, prod)
// RG: rg-{projectName}-{environment}
// ============================================================================

// ─────────────────────────────────────────────────────────────────────────────
// PARAMETERS
// ─────────────────────────────────────────────────────────────────────────────

@minLength(3)
@maxLength(10)
param projectName string

@minLength(2)
@maxLength(10)
param environment string

param location string
param tags object

// References to shared resources
param logAnalyticsCustomerId string
@secure()
param logAnalyticsSharedKey string
@secure()
param cosmosConnectionString string
@secure()
param acrCredential string
param acrLoginServer string
param acrUsername string

// Scheduler Job parameters
@description('Cron expression for scheduler (UTC)')
param cronSchedule string = '0 10 * * *'

@description('Max execution time in seconds for scheduler job')
param schedulerReplicaTimeout int = 600

@description('Number of retries on failure')
param schedulerReplicaRetryLimit int = 1

// ─────────────────────────────────────────────────────────────────────────────
// CONTAINER IMAGES - Passed from deploy.sh
// ─────────────────────────────────────────────────────────────────────────────

@description('Full image URL for BFF container')
param bffImage string

@description('Full image URL for Worker container')
param workerImage string

@description('Full image URL for Scheduler Job container')
param schedulerImage string

// Unique suffix per environment
var uniqueSuffix = uniqueString(subscription().subscriptionId, projectName, environment)

// ─────────────────────────────────────────────────────────────────────────────
// VARIABLES - Resource names (WITH environment suffix)
// ─────────────────────────────────────────────────────────────────────────────

var containerAppEnvName = 'cae-${projectName}-${environment}'
// Storage: min 3 chars, max 24, lowercase alphanumeric only
var storageAccountName = 'st${projectName}${take(uniqueSuffix, 8)}'
var staticWebAppName = 'swa-${projectName}-${environment}'
var keyVaultName = 'kv-${projectName}-${environment}-${take(uniqueSuffix, 4)}'
var managedIdentityName = 'id-${projectName}-${environment}'

// Container Apps names
var bffAppName = 'ca-bff-${environment}'
var workerAppName = 'ca-worker-${environment}'

// Storage connection string for queue scaling
var storageConnectionString = 'DefaultEndpointsProtocol=https;AccountName=${storageAccountName};AccountKey=${storageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'

// ============================================================================
// 1. CONTAINER APPS ENVIRONMENT (per environment)
// ============================================================================

resource containerAppEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: containerAppEnvName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    zoneRedundant: false
  }
}

// ============================================================================
// 2. STORAGE ACCOUNT (per environment - for files and queues)
// ============================================================================

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  tags: tags
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    publicNetworkAccess: 'Enabled'
  }
}

// Blob service for file storage
resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storageAccount
  name: 'default'
}

// Example blob container - customize for your needs
resource uploadsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'uploads'
  properties: {
    publicAccess: 'None'
  }
}

// Queue service for async jobs
resource queueService 'Microsoft.Storage/storageAccounts/queueServices@2023-05-01' = {
  parent: storageAccount
  name: 'default'
}

// Example queue - customize for your process types
resource exampleQueue 'Microsoft.Storage/storageAccounts/queueServices/queues@2023-05-01' = {
  parent: queueService
  name: 'queue-example'
}

// ============================================================================
// 3. KEY VAULT (per environment - for environment-specific secrets)
// ============================================================================

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    publicNetworkAccess: 'Enabled'
  }
}

// Environment secrets
resource cosmosConnectionStringSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'cosmos-connection-string'
  properties: {
    value: cosmosConnectionString
  }
}

resource storageConnectionStringSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'storage-connection-string'
  properties: {
    value: storageConnectionString
  }
}

resource acrCredentialSecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'acr-password'
  properties: {
    value: acrCredential
  }
}

// ============================================================================
// 4. MANAGED IDENTITY (per environment)
// ============================================================================

resource managedIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: managedIdentityName
  location: location
  tags: tags
}

// Role: Key Vault Secrets User
resource kvSecretsRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, managedIdentity.id, '4633458b-17de-408a-b874-0445c86b69e6')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// Role: Key Vault Crypto User
resource kvCryptoRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, managedIdentity.id, '12338af0-0e69-4776-bea7-57ae8d297424')
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '12338af0-0e69-4776-bea7-57ae8d297424')
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// Role: Storage Blob Data Contributor
resource storageBlobRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, managedIdentity.id, 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
  scope: storageAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'ba92f5b4-2d11-453d-a403-e96b0029c9fe')
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// Role: Storage Queue Data Contributor
resource storageQueueRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storageAccount.id, managedIdentity.id, '974c5e8b-45b9-4653-ba55-5f855dd0fb88')
  scope: storageAccount
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '974c5e8b-45b9-4653-ba55-5f855dd0fb88')
    principalId: managedIdentity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// ============================================================================
// 5. STATIC WEB APP (per environment - FREE TIER)
// ============================================================================

resource staticWebApp 'Microsoft.Web/staticSites@2023-12-01' = {
  name: staticWebAppName
  location: 'eastus2'  // SWA has limited region availability
  tags: tags
  sku: {
    name: 'Free'
    tier: 'Free'
  }
  properties: {
    stagingEnvironmentPolicy: 'Enabled'
    allowConfigFileUpdates: true
    buildProperties: {
      appLocation: '/front'
      apiLocation: ''
      outputLocation: '.next'
    }
  }
}

// ============================================================================
// 6. CONTAINER APPS (BFF and Workers)
// ============================================================================

// BFF - Backend for Frontend (Main API)
resource bffApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: bffAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${managedIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerAppEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8080
        transport: 'http'
        allowInsecure: false
      }
      registries: [
        {
          server: acrLoginServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
      secrets: [
        {
          name: 'acr-password'
          value: acrCredential
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'bff'
          image: bffImage
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'ENVIRONMENT', value: environment }
            { name: 'LOG_LEVEL', value: environment == 'prod' ? 'INFO' : 'DEBUG' }
            { name: 'DATABASE_NAME', value: '${projectName}_${environment}' }
            { name: 'KEY_VAULT_NAME', value: keyVault.name }
            { name: 'KEY_VAULT_URI', value: keyVault.properties.vaultUri }
            { name: 'STORAGE_ACCOUNT_NAME', value: storageAccount.name }
            { name: 'AZURE_CLIENT_ID', value: managedIdentity.properties.clientId }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
        rules: [
          {
            name: 'memory-scaling'
            custom: {
              type: 'memory'
              metadata: {
                type: 'Utilization'
                value: '60'
              }
            }
          }
        ]
      }
    }
  }
}

// Worker - Queue-based background processor
resource workerApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: workerAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${managedIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerAppEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false  // Internal only
        targetPort: 8080
        transport: 'http'
      }
      registries: [
        {
          server: acrLoginServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
      secrets: [
        {
          name: 'acr-password'
          value: acrCredential
        }
        {
          name: 'storage-connection-string'
          value: storageConnectionString
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'worker'
          image: workerImage
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'ENVIRONMENT', value: environment }
            { name: 'LOG_LEVEL', value: environment == 'prod' ? 'INFO' : 'DEBUG' }
            { name: 'DATABASE_NAME', value: '${projectName}_${environment}' }
            { name: 'KEY_VAULT_NAME', value: keyVault.name }
            { name: 'KEY_VAULT_URI', value: keyVault.properties.vaultUri }
            { name: 'STORAGE_ACCOUNT_NAME', value: storageAccount.name }
            { name: 'AZURE_CLIENT_ID', value: managedIdentity.properties.clientId }
          ]
        }
      ]
      scale: {
        minReplicas: 0  // Scale to zero when no work
        maxReplicas: 10
        rules: [
          {
            name: 'queue-scaling'
            azureQueue: {
              queueName: 'queue-example'
              queueLength: 3  // 1 replica per 3 messages
              auth: [
                {
                  secretRef: 'storage-connection-string'
                  triggerParameter: 'connection'
                }
              ]
            }
          }
        ]
      }
    }
  }
}

// ============================================================================
// 7. SCHEDULER JOB (ACA Job)
// ============================================================================

resource schedulerJob 'Microsoft.App/jobs@2024-03-01' = {
  name: 'job-scheduler-${environment}'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${managedIdentity.id}': {}
    }
  }
  properties: {
    environmentId: containerAppEnv.id
    configuration: {
      triggerType: 'Schedule'
      replicaTimeout: schedulerReplicaTimeout
      replicaRetryLimit: schedulerReplicaRetryLimit
      scheduleTriggerConfig: {
        cronExpression: cronSchedule
        parallelism: 1
        replicaCompletionCount: 1
      }
      registries: [
        {
          server: acrLoginServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
      secrets: [
        {
          name: 'acr-password'
          value: acrCredential
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'scheduler'
          image: schedulerImage
          command: ['python', 'main.py', 'example-task']
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'ENVIRONMENT', value: environment }
            { name: 'LOG_LEVEL', value: environment == 'prod' ? 'INFO' : 'DEBUG' }
            { name: 'DATABASE_NAME', value: '${projectName}_${environment}' }
            { name: 'KEY_VAULT_NAME', value: keyVault.name }
            { name: 'KEY_VAULT_URI', value: keyVault.properties.vaultUri }
            { name: 'STORAGE_ACCOUNT_NAME', value: storageAccount.name }
            { name: 'AZURE_CLIENT_ID', value: managedIdentity.properties.clientId }
          ]
        }
      ]
    }
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// OUTPUTS
// ─────────────────────────────────────────────────────────────────────────────

@description('Container Apps Environment FQDN')
output containerAppEnvFqdn string = containerAppEnv.properties.defaultDomain

@description('Container Apps Environment ID')
output containerAppEnvId string = containerAppEnv.id

@description('BFF URL')
output bffUrl string = 'https://${bffApp.properties.configuration.ingress.fqdn}'

@description('Worker URL')
output workerUrl string = 'https://${workerApp.properties.configuration.ingress.fqdn}'

@description('Storage Account name')
output storageAccountName string = storageAccount.name

@description('Storage Account endpoint')
output storageEndpoint string = storageAccount.properties.primaryEndpoints.blob

@description('Static Web App URL')
output staticWebAppUrl string = 'https://${staticWebApp.properties.defaultHostname}'

@description('Static Web App name')
output staticWebAppName string = staticWebApp.name

@description('Key Vault name')
output keyVaultName string = keyVault.name

@description('Key Vault URI')
output keyVaultUri string = keyVault.properties.vaultUri

@description('Managed Identity ID')
output managedIdentityId string = managedIdentity.id

@description('Managed Identity Client ID')
output managedIdentityClientId string = managedIdentity.properties.clientId

@description('Managed Identity Principal ID (for cross-RG role assignments)')
output managedIdentityPrincipalId string = managedIdentity.properties.principalId

@description('Scheduler Job name')
output schedulerJobName string = schedulerJob.name
