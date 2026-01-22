#!/bin/bash

# Deployment script for VM
# This script is executed on the VM after files are copied

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "Starting deployment..."
echo "=========================================="

# Load environment variables if .env exists
if [ -f .env ]; then
    echo "Loading environment variables from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Stop existing containers gracefully
echo "Stopping existing containers..."
docker compose down --remove-orphans || true

# Remove old images (optional - uncomment if you want to clean up)
# echo "Removing old images..."
# docker compose down --rmi all || true

# Build new images
echo "Building Docker images..."
docker compose build --no-cache

# Start services
echo "Starting services..."
docker compose up -d

# Wait for services to be healthy
echo "Waiting for services to be healthy..."
sleep 10

# Check service health
echo "Checking service status..."
MAX_RETRIES=30
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if docker compose ps | grep -q "healthy\|Up"; then
        echo "Services are running!"
        break
    fi
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo "Waiting for services... ($RETRY_COUNT/$MAX_RETRIES)"
    sleep 5
done

# Show final status
echo "=========================================="
echo "Deployment Status:"
echo "=========================================="
docker compose ps

echo "=========================================="
echo "Service Logs (last 20 lines):"
echo "=========================================="
docker compose logs --tail=20

echo "=========================================="
echo "Deployment completed!"
echo "=========================================="
