// ============================================================================
// MAIN DEPLOYMENT - Multi-tenant SaaS Infrastructure
// ============================================================================
// 2 Resource Groups:
//   - rg-{projectName}-shared: Shared resources (Cosmos, ACR, Log Analytics)
//   - rg-{projectName}-{env}: Per-environment resources (Container Apps, Storage)
//
// Deployment:
//   az deployment sub create -l eastus -f main.bicep --parameters environment=dev projectName=myapp
// ============================================================================

targetScope = 'subscription'

// ─────────────────────────────────────────────────────────────────────────────
// PARAMETERS
// ─────────────────────────────────────────────────────────────────────────────

@description('Project name (used as prefix for all resources)')
@minLength(3)
@maxLength(10)
param projectName string

@description('Environment: dev, staging, prod')
@allowed(['dev', 'staging', 'prod'])
param environment string = 'dev'

@description('Azure region for resources')
param location string = 'eastus'

@description('Common tags for all resources')
param tags object = {
  project: projectName
  environment: environment
  managedBy: 'bicep'
}

// Container images - passed from deploy.sh to preserve current images
@description('Full image URL for BFF container')
param bffImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('Full image URL for Worker container')
param workerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

@description('Full image URL for Scheduler Job container')
param schedulerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

// ─────────────────────────────────────────────────────────────────────────────
// VARIABLES
// ─────────────────────────────────────────────────────────────────────────────

var sharedResourceGroupName = 'rg-${projectName}-shared'
var envResourceGroupName = 'rg-${projectName}-${environment}'
var sharedTags = {
  project: projectName
  environment: 'shared'
  managedBy: 'bicep'
}

// ─────────────────────────────────────────────────────────────────────────────
// RESOURCE GROUPS
// ─────────────────────────────────────────────────────────────────────────────

resource rgShared 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: sharedResourceGroupName
  location: location
  tags: sharedTags
}

resource rgEnv 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: envResourceGroupName
  location: location
  tags: tags
}

// ─────────────────────────────────────────────────────────────────────────────
// MODULE: Shared resources (deployed once)
// ─────────────────────────────────────────────────────────────────────────────

module shared 'modules/shared.bicep' = {
  scope: rgShared
  name: 'shared-resources'
  params: {
    projectName: projectName
    location: location
    tags: sharedTags
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// MODULE: Environment resources
// ─────────────────────────────────────────────────────────────────────────────

module env 'modules/environment.bicep' = {
  scope: rgEnv
  name: 'env-resources'
  params: {
    projectName: projectName
    environment: environment
    location: location
    tags: tags
    // References to shared resources
    logAnalyticsCustomerId: shared.outputs.logAnalyticsCustomerId
    logAnalyticsSharedKey: shared.outputs.logAnalyticsSharedKey
    cosmosConnectionString: shared.outputs.cosmosConnectionString
    acrCredential: shared.outputs.acrCredential
    acrLoginServer: shared.outputs.acrLoginServer
    acrUsername: shared.outputs.acrUsername
    // Container images (from deploy.sh)
    bffImage: bffImage
    workerImage: workerImage
    schedulerImage: schedulerImage
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// OUTPUTS - Shared
// ─────────────────────────────────────────────────────────────────────────────

@description('Shared Resource Group name')
output sharedResourceGroupName string = rgShared.name

@description('Container Registry URL')
output acrLoginServer string = shared.outputs.acrLoginServer

@description('ACR name')
output acrName string = shared.outputs.acrName

@description('Cosmos DB Account name')
output cosmosAccountName string = shared.outputs.cosmosAccountName

@description('Log Analytics name')
output logAnalyticsName string = shared.outputs.logAnalyticsName

// ─────────────────────────────────────────────────────────────────────────────
// OUTPUTS - Environment
// ─────────────────────────────────────────────────────────────────────────────

@description('Environment Resource Group name')
output envResourceGroupName string = rgEnv.name

@description('Container Apps Environment FQDN')
output containerAppEnvFqdn string = env.outputs.containerAppEnvFqdn

@description('BFF URL')
output bffUrl string = env.outputs.bffUrl

@description('Worker URL')
output workerUrl string = env.outputs.workerUrl

@description('Storage Account name')
output storageAccountName string = env.outputs.storageAccountName

@description('Static Web App URL')
output staticWebAppUrl string = env.outputs.staticWebAppUrl

@description('Static Web App name')
output staticWebAppName string = env.outputs.staticWebAppName

@description('Key Vault URI')
output keyVaultUri string = env.outputs.keyVaultUri

@description('Managed Identity ID')
output managedIdentityId string = env.outputs.managedIdentityId

@description('Managed Identity Client ID')
output managedIdentityClientId string = env.outputs.managedIdentityClientId

@description('Scheduler Job name')
output schedulerJobName string = env.outputs.schedulerJobName
