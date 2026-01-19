# Infrastructure Guidelines

Azure infrastructure deployment guide using Bicep.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Azure Subscription                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │           rg-{project}-shared (Shared Resources)         │   │
│  │                                                          │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │   │
│  │  │  Cosmos DB   │  │     ACR      │  │ Log Analytics│   │   │
│  │  │  (MongoDB)   │  │  (Registry)  │  │   (Logs)     │   │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │           rg-{project}-{env} (Per Environment)           │   │
│  │                                                          │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │   │
│  │  │ Container    │  │   Storage    │  │  Key Vault   │   │   │
│  │  │ Apps Env     │  │  (Queues)    │  │  (Secrets)   │   │   │
│  │  ├──────────────┤  └──────────────┘  └──────────────┘   │   │
│  │  │ - BFF        │                                        │   │
│  │  │ - Worker     │  ┌──────────────┐  ┌──────────────┐   │   │
│  │  │ - Scheduler  │  │ Static Web   │  │  Managed     │   │   │
│  │  └──────────────┘  │ App (Front)  │  │  Identity    │   │   │
│  │                    └──────────────┘  └──────────────┘   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Resource Groups

| Resource Group | Purpose | Resources |
|----------------|---------|-----------|
| `rg-{project}-shared` | Shared across environments | Cosmos DB, ACR, Log Analytics |
| `rg-{project}-dev` | Development environment | Container Apps, Storage, Key Vault, SWA |
| `rg-{project}-staging` | Staging environment | Same as dev |
| `rg-{project}-prod` | Production environment | Same as dev |

## Prerequisites

1. **Azure CLI** installed and logged in
2. **Subscription** with appropriate permissions
3. **Resource providers** registered:

```bash
az provider register --namespace Microsoft.App
az provider register --namespace Microsoft.DocumentDB
az provider register --namespace Microsoft.Storage
az provider register --namespace Microsoft.KeyVault
az provider register --namespace Microsoft.Web
```

## Deployment

### Initial Deployment

```bash
cd infra

# Deploy dev environment
./deploy.sh dev myproject eastus

# Deploy staging
./deploy.sh staging myproject eastus

# Deploy production
./deploy.sh prod myproject eastus
```

### What Gets Created

**Shared Resources:**
- **Cosmos DB** - MongoDB API, serverless tier
- **Container Registry** - Basic SKU, admin enabled
- **Log Analytics** - 30-day retention

**Per-Environment:**
- **Container Apps Environment** - Serverless containers
- **Container App: BFF** - Backend for Frontend API
- **Container App: Worker** - Background job processor
- **Container Apps Job: Scheduler** - Cron job runner
- **Storage Account** - Queues for async processing
- **Key Vault** - Secrets management
- **Static Web App** - Frontend hosting
- **Managed Identity** - For secure access

## Container Deployment

### Build and Push Images

```bash
# Login to ACR
az acr login --name acr{project}shared

# Build and push BFF
docker build -t acr{project}shared.azurecr.io/bff:v1.0.0 ./back/bff
docker push acr{project}shared.azurecr.io/bff:v1.0.0

# Build and push Worker
docker build -t acr{project}shared.azurecr.io/worker:v1.0.0 ./back/worker-template
docker push acr{project}shared.azurecr.io/worker:v1.0.0

# Build and push Scheduler
docker build -t acr{project}shared.azurecr.io/scheduler:v1.0.0 ./back/scheduler
docker push acr{project}shared.azurecr.io/scheduler:v1.0.0
```

### Update Container Apps

```bash
# Update BFF
az containerapp update \
  --name ca-{project}-bff-dev \
  --resource-group rg-{project}-dev \
  --image acr{project}shared.azurecr.io/bff:v1.0.0

# Update Worker
az containerapp update \
  --name ca-{project}-worker-dev \
  --resource-group rg-{project}-dev \
  --image acr{project}shared.azurecr.io/worker:v1.0.0
```

## Environment Variables

Container Apps receive these environment variables:

| Variable | Source | Description |
|----------|--------|-------------|
| `MONGODB_URI` | Key Vault | Cosmos DB connection string |
| `AZURE_STORAGE_CONNECTION_STRING` | Key Vault | Storage account connection |
| `ENVIRONMENT` | Bicep param | dev, staging, prod |
| `AZURE_CLIENT_ID` | Managed Identity | For Azure SDK auth |

## Secrets Management

### Adding Secrets to Key Vault

```bash
# Add a secret
az keyvault secret set \
  --vault-name kv-{project}-dev \
  --name "CLERK-SECRET-KEY" \
  --value "sk_test_xxx"

# Reference in Container App
az containerapp update \
  --name ca-{project}-bff-dev \
  --resource-group rg-{project}-dev \
  --set-env-vars "CLERK_SECRET_KEY=secretref:clerk-secret-key"
```

## Scaling Configuration

### BFF (API)
- Min replicas: 0 (scales to zero)
- Max replicas: 10
- Scale rule: HTTP requests (10 concurrent)

### Worker
- Min replicas: 0
- Max replicas: 5
- Scale rule: Queue length (10 messages)

### Scheduler
- Runs on cron schedule (configurable)
- Single execution per trigger

## Monitoring

### View Logs

```bash
# BFF logs
az containerapp logs show \
  --name ca-{project}-bff-dev \
  --resource-group rg-{project}-dev \
  --follow

# Query Log Analytics
az monitor log-analytics query \
  --workspace {workspace-id} \
  --analytics-query "ContainerAppConsoleLogs_CL | where ContainerAppName_s == 'ca-{project}-bff-dev' | take 100"
```

### Metrics

View metrics in Azure Portal:
- Container Apps > Metrics
- Key metrics: Requests, CPU, Memory, Replicas

## Cost Optimization

1. **Serverless Cosmos DB** - Pay per request, not provisioned throughput
2. **Scale to zero** - Container Apps scale down when idle
3. **Basic ACR** - Sufficient for most projects
4. **Shared resources** - Cosmos DB and ACR shared across environments

### Estimated Monthly Cost (Dev)

| Resource | Estimated Cost |
|----------|----------------|
| Cosmos DB (serverless) | $5-20 |
| Container Apps | $0-50 |
| Storage | $1-5 |
| Key Vault | $0-1 |
| Static Web App | Free tier |
| **Total** | **$10-80** |

## Troubleshooting

### Container App Won't Start

```bash
# Check logs
az containerapp logs show --name {app-name} --resource-group {rg}

# Check revision status
az containerapp revision list --name {app-name} --resource-group {rg}
```

### Database Connection Issues

```bash
# Verify connection string in Key Vault
az keyvault secret show --vault-name {kv-name} --name "mongodb-uri"

# Test from local with same connection string
mongosh "mongodb://..."
```

### Queue Not Processing

```bash
# Check queue message count
az storage queue list --account-name {storage-account}

# Verify worker is running
az containerapp show --name {worker-name} --resource-group {rg}
```

## File Structure

```
infra/
├── main.bicep              # Main deployment (subscription scope)
├── modules/
│   ├── shared.bicep        # Shared resources module
│   └── environment.bicep   # Per-environment module
├── deploy.sh               # Deployment script
└── deploy-container.sh     # Container update script
```

## Best Practices

1. **Use Managed Identity** - Never store connection strings in code
2. **Tag all resources** - For cost tracking and organization
3. **Separate environments** - Different resource groups per environment
4. **Automate deployments** - Use CI/CD pipelines
5. **Monitor costs** - Set up cost alerts in Azure
