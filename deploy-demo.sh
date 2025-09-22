#!/bin/bash

# Demo VMSS Deployment Script
# Creates a small, cost-effective VMSS for autoscaling demonstration

set -euo pipefail

# Configuration
# Accept resource group name as parameter, fallback to timestamp
RESOURCE_GROUP="${1:-demo-vmss-rg-$(date +%m%d%H%M)}"
LOCATION="eastus"
TEMPLATE_FILE="demo-vmss-template.json"
DEPLOYMENT_NAME="demo-vmss-deployment-$(date +%s)"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Azure CLI is installed and logged in
check_azure_cli() {
    if ! command -v az &> /dev/null; then
        log_error "Azure CLI is not installed"
        exit 1
    fi
    
    if ! az account show &> /dev/null; then
        log_error "Not logged in to Azure. Run 'az login' first"
        exit 1
    fi
    
    log_info "Azure CLI check passed"
}

# Create resource group if it doesn't exist
create_resource_group() {
    log_info "Checking if resource group exists..."
    
    if ! az group show --name "$RESOURCE_GROUP" &> /dev/null; then
        log_info "Creating resource group: $RESOURCE_GROUP"
        az group create --name "$RESOURCE_GROUP" --location "$LOCATION"
    else
        log_info "Resource group already exists: $RESOURCE_GROUP"
    fi
}

# Deploy VMSS template
deploy_vmss() {
    log_info "Starting VMSS deployment..."
    log_info "Template: $TEMPLATE_FILE"
    log_info "Deployment: $DEPLOYMENT_NAME"
    
    if [[ ! -f "$TEMPLATE_FILE" ]]; then
        log_error "Template file not found: $TEMPLATE_FILE"
        exit 1
    fi
    
    # Deploy template
    az deployment group create \
        --resource-group "$RESOURCE_GROUP" \
        --name "$DEPLOYMENT_NAME" \
        --template-file "$TEMPLATE_FILE" \
        --parameters vmssName="demo-vmss" \
                     vmSku="Standard_B1s" \
                     instanceCount=2 \
                     adminUsername="azureuser" \
                     adminPassword="Demo@Password123!" \
        --verbose
    
    if [[ $? -eq 0 ]]; then
        log_info "VMSS deployment completed successfully!"
    else
        log_error "VMSS deployment failed"
        exit 1
    fi
}

# Get deployment outputs
show_outputs() {
    log_info "Getting deployment outputs..."
    
    # Get public IP
    public_ip=$(az deployment group show \
        --resource-group "$RESOURCE_GROUP" \
        --name "$DEPLOYMENT_NAME" \
        --query "properties.outputs.loadBalancerPublicIP.value" \
        --output tsv)
    
    # Get VMSS resource ID
    vmss_id=$(az deployment group show \
        --resource-group "$RESOURCE_GROUP" \
        --name "$DEPLOYMENT_NAME" \
        --query "properties.outputs.vmssResourceId.value" \
        --output tsv)
    
    echo ""
    log_info "=== DEMO VMSS DEPLOYMENT COMPLETE ==="
    echo ""
    echo "📊 Resource Group: $RESOURCE_GROUP"
    echo "🖥️  VMSS Name: demo-vmss"
    echo "📍 Location: $LOCATION"
    echo "🌐 Public IP: $public_ip"
    echo "🔗 VMSS Resource ID: $vmss_id"
    echo ""
    log_info "=== DEMO CONFIGURATION ==="
    echo ""
    echo "🤖 VM Size: Standard_B1s (1 vCPU, 1GB RAM)"
    echo "📈 Initial Instances: 2"
    echo "📊 Max Instances: 5"
    echo "⚡ Scale Up: CPU > 70% for 2 minutes"
    echo "📉 Scale Down: CPU < 70% for 2 minutes"
    echo "💰 Estimated Cost: ~$10-20/month"
    echo ""
    log_info "=== NEXT STEPS ==="
    echo ""
    echo "1. Update your telegram bot config.json:"
    echo "   - resource_group: \"$RESOURCE_GROUP\""
    echo "   - vmss_name: \"demo-vmss\""
    echo ""
    echo "2. Test the web application:"
    echo "   curl http://$public_ip"
    echo ""
    echo "3. Start the Telegram bot and test autoscaling!"
    echo ""
}

# Main execution
main() {
    echo ""
    log_info "=== AZURE VMSS DEMO DEPLOYMENT ==="
    echo ""
    
    check_azure_cli
    create_resource_group
    deploy_vmss
    show_outputs
    
    log_info "Demo VMSS deployment completed successfully! 🎉"
}

# Cleanup function
cleanup_demo() {
    log_warn "This will DELETE the entire demo resource group: $RESOURCE_GROUP"
    read -p "Are you sure? (yes/no): " confirm
    
    if [[ "$confirm" == "yes" ]]; then
        log_info "Deleting resource group: $RESOURCE_GROUP"
        az group delete --name "$RESOURCE_GROUP" --yes --no-wait
        log_info "Cleanup initiated. Resources will be deleted in the background."
    else
        log_info "Cleanup cancelled."
    fi
}

# Handle command line arguments
if [[ "${1:-}" == "cleanup" ]]; then
    cleanup_demo
else
    main
fi
