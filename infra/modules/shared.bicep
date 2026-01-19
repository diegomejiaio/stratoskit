// ============================================================================
// SHARED RESOURCES - Resources shared across environments
// ============================================================================
// These resources are deployed ONCE and reused by all environments
// RG: rg-{projectName}-shared
// ============================================================================

// ─────────────────────────────────────────────────────────────────────────────
// PARAMETERS
// ─────────────────────────────────────────────────────────────────────────────

@minLength(3)
@maxLength(10)
param projectName string

param location string
param tags object

// Unique suffix based on subscription (without environment for consistency)
var uniqueSuffix = uniqueString(subscription().subscriptionId, projectName)

// ─────────────────────────────────────────────────────────────────────────────
// VARIABLES - Resource names (WITHOUT environment suffix)
// ─────────────────────────────────────────────────────────────────────────────

var logAnalyticsName = 'log-${projectName}'
// ACR: min 5 chars, max 50, alphanumeric only
var acrName = 'acr${projectName}${take(uniqueSuffix, 8)}'
// Cosmos DB: globally unique names
var cosmosAccountName = 'cosmos-${projectName}-${take(uniqueSuffix, 6)}'

// ============================================================================
// 1. LOG ANALYTICS (shared by all Container Apps Environments)
// ============================================================================

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
  }
}

// ============================================================================
// 2. CONTAINER REGISTRY (shared - images tagged by environment)
// ============================================================================

resource acr 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' = {
  name: acrName
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: true
  }
}

// ============================================================================
// 3. COSMOS DB (shared - each environment uses its own database)
// ============================================================================

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: cosmosAccountName
  location: location
  tags: tags
  kind: 'MongoDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    capabilities: [
      { name: 'EnableMongo' }
      { name: 'EnableServerless' }
    ]
    apiProperties: {
      serverVersion: '4.2'
    }
    locations: [
      {
        locationName: location
        failoverPriority: 0
      }
    ]
    publicNetworkAccess: 'Enabled'
    isVirtualNetworkFilterEnabled: false
  }
}

// Databases per environment (created in shared because Cosmos is shared)
resource cosmosDatabaseDev 'Microsoft.DocumentDB/databaseAccounts/mongodbDatabases@2024-11-15' = {
  parent: cosmosAccount
  name: '${projectName}_dev'
  properties: {
    resource: {
      id: '${projectName}_dev'
    }
  }
}

resource cosmosDatabaseStaging 'Microsoft.DocumentDB/databaseAccounts/mongodbDatabases@2024-11-15' = {
  parent: cosmosAccount
  name: '${projectName}_staging'
  properties: {
    resource: {
      id: '${projectName}_staging'
    }
  }
}

resource cosmosDatabaseProd 'Microsoft.DocumentDB/databaseAccounts/mongodbDatabases@2024-11-15' = {
  parent: cosmosAccount
  name: '${projectName}_prod'
  properties: {
    resource: {
      id: '${projectName}_prod'
    }
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// OUTPUTS
// ─────────────────────────────────────────────────────────────────────────────

@description('Log Analytics Workspace ID')
output logAnalyticsId string = logAnalytics.id

@description('Log Analytics Customer ID (for Container Apps)')
output logAnalyticsCustomerId string = logAnalytics.properties.customerId

@description('Log Analytics Shared Key (for Container Apps)')
#disable-next-line outputs-should-not-contain-secrets
output logAnalyticsSharedKey string = logAnalytics.listKeys().primarySharedKey

@description('Log Analytics name')
output logAnalyticsName string = logAnalytics.name

@description('Container Registry login URL')
output acrLoginServer string = acr.properties.loginServer

@description('ACR name')
output acrName string = acr.name

@description('ACR username')
#disable-next-line outputs-should-not-contain-secrets
output acrUsername string = acr.listCredentials().username

@description('ACR password')
#disable-next-line outputs-should-not-contain-secrets
output acrCredential string = acr.listCredentials().passwords[0].value

@description('Cosmos DB Account name')
output cosmosAccountName string = cosmosAccount.name

@description('Cosmos DB Account ID')
output cosmosAccountId string = cosmosAccount.id

@description('Cosmos DB Connection String')
#disable-next-line outputs-should-not-contain-secrets
output cosmosConnectionString string = cosmosAccount.listConnectionStrings().connectionStrings[0].connectionString
