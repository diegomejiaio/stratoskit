#!/bin/bash
# ============================================================================
# Deploy Infrastructure
# ============================================================================
# Usage: ./deploy.sh [environment] [project-name]
# Example: ./deploy.sh dev myapp
# ============================================================================

set -e

ENV=${1:-dev}
PROJECT_NAME=${2:-myapp}
LOCATION=${3:-eastus}

echo "Deploying infrastructure..."
echo "  Environment: $ENV"
echo "  Project: $PROJECT_NAME"
echo "  Location: $LOCATION"

# Function to get current container image or use placeholder
get_current_image() {
    local container_app_name=$1
    local resource_group="rg-${PROJECT_NAME}-${ENV}"
    
    # Try to get current image, if fails use placeholder
    image=$(az containerapp show \
        --name "$container_app_name" \
        --resource-group "$resource_group" \
        --query "properties.template.containers[0].image" \
        --output tsv 2>/dev/null || echo "")
    
    if [ -z "$image" ]; then
        echo "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
    else
        echo "$image"
    fi
}

# Get current images (preserves running containers during infra updates)
BFF_IMAGE=$(get_current_image "ca-bff-${ENV}")
WORKER_IMAGE=$(get_current_image "ca-worker-${ENV}")
SCHEDULER_IMAGE=$(get_current_image "job-scheduler-${ENV}")

echo ""
echo "Container images:"
echo "  BFF: $BFF_IMAGE"
echo "  Worker: $WORKER_IMAGE"
echo "  Scheduler: $SCHEDULER_IMAGE"
echo ""

# Deploy
az deployment sub create \
    --location "$LOCATION" \
    --template-file main.bicep \
    --parameters \
        projectName="$PROJECT_NAME" \
        environment="$ENV" \
        location="$LOCATION" \
        bffImage="$BFF_IMAGE" \
        workerImage="$WORKER_IMAGE" \
        schedulerImage="$SCHEDULER_IMAGE" \
    --name "deploy-${PROJECT_NAME}-${ENV}-$(date +%Y%m%d%H%M%S)"

echo ""
echo "Deployment complete!"
echo ""
echo "Outputs:"
az deployment sub show \
    --name "$(az deployment sub list --query "[?contains(name, 'deploy-${PROJECT_NAME}-${ENV}')].name | sort(@) | [-1]" -o tsv)" \
    --query "properties.outputs" \
    --output table
