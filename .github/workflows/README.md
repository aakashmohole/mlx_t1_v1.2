# CI/CD Deployment Guide

This repository uses GitHub Actions to automatically build and deploy the Docker Compose application to a VM.

## Overview

The CI/CD pipeline consists of two main jobs:

1. **Build Job**: Builds Docker images and validates Docker Compose configuration
2. **Deploy Job**: Deploys the application to the VM (only on main branch)

## Prerequisites

### On GitHub Repository

1. Go to your repository settings
2. Navigate to **Settings** → **Secrets and variables** → **Actions**
3. Add the following secrets:

#### Required Secrets

| Secret Name | Description | Example |
|------------|-------------|---------|
| `VM_HOST` | IP address or hostname of the deployment VM | `192.168.1.100` or `vm.example.com` |
| `VM_USER` | SSH username for the VM | `ubuntu` or `deploy` |
| `VM_SSH_PRIVATE_KEY` | Private SSH key for authentication | Content of `~/.ssh/id_rsa` |
| `VM_DEPLOY_PATH` | Path on VM where code will be deployed | `/opt/data-ml-pipeline` or `/home/ubuntu/app` |

### On Deployment VM

1. **Install Docker and Docker Compose**:
   ```bash
   # Update system
   sudo apt-get update
   
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Install Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   
   # Add user to docker group (replace $USER with your username)
   sudo usermod -aG docker $USER
   ```

2. **Create deployment directory**:
   ```bash
   sudo mkdir -p /opt/data-ml-pipeline
   sudo chown $USER:$USER /opt/data-ml-pipeline
   ```

3. **Set up SSH key authentication**:
   ```bash
   # On your local machine, generate SSH key if you don't have one
   ssh-keygen -t rsa -b 4096 -C "github-actions"
   
   # Copy public key to VM
   ssh-copy-id -i ~/.ssh/id_rsa.pub $VM_USER@$VM_HOST
   
   # Test SSH connection
   ssh $VM_USER@$VM_HOST
   ```

4. **Ensure required ports are open**:
   - Port 8080 (Airflow webserver)
   - Port 5000 (MLflow)
   - Port 22 (SSH)

## Workflow Triggers

The workflow runs automatically on:
- Push to `main` or `develop` branches
- Pull requests to `main` branch
- Manual trigger via `workflow_dispatch`

**Note**: Deployment to VM only happens on pushes to `main` branch (not on PRs or manual triggers by default).

## Workflow Steps

### Build Job

1. Checkout code
2. Set up Docker Buildx
3. Build Docker images using `docker compose build`
4. Validate Docker Compose configuration

### Deploy Job

1. Checkout code
2. Set up SSH agent with private key
3. Add VM to known hosts
4. Copy files to VM using `rsync`
5. Execute deployment script on VM
6. Verify deployment status

## Deployment Script

The `deploy.sh` script performs the following on the VM:

1. Stops existing containers
2. Builds new Docker images
3. Starts services with `docker compose up -d`
4. Waits for services to be healthy
5. Displays service status and logs

## Manual Deployment

If you need to deploy manually:

```bash
# On the VM
cd /opt/data-ml-pipeline  # or your deployment path
./deploy.sh
```

## Troubleshooting

### SSH Connection Issues

```bash
# Test SSH connection
ssh -v $VM_USER@$VM_HOST

# Check if key is added correctly
ssh-add -l
```

### Docker Permission Issues

```bash
# Add user to docker group
sudo usermod -aG docker $USER
# Log out and log back in
```

### Service Health Check Failures

```bash
# Check service logs
docker compose logs webserver
docker compose logs scheduler
docker compose logs mlflow

# Check service status
docker compose ps
```

### Port Conflicts

```bash
# Check if ports are in use
sudo netstat -tulpn | grep -E '8080|5000'

# Stop conflicting services
sudo systemctl stop <service-name>
```

## Environment Variables

Create a `.env` file on the VM with required environment variables:

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1

# S3 Configuration
S3_INPUT_BUCKET=your-input-bucket
S3_OUTPUT_BUCKET=your-output-bucket

# Airflow Configuration
AIRFLOW__CORE__EXECUTOR=SequentialExecutor
AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=sqlite:////opt/airflow/airflow.db

# MLflow Configuration
MLFLOW_TRACKING_URI=http://mlflow:5000
```

**Important**: Never commit `.env` files to the repository. Use GitHub Secrets for sensitive values.

## Security Best Practices

1. **SSH Keys**: Use dedicated SSH keys for CI/CD, not your personal keys
2. **Secrets**: Rotate secrets regularly
3. **Firewall**: Restrict SSH access to specific IPs if possible
4. **User Permissions**: Use a dedicated deployment user with minimal privileges
5. **Environment Variables**: Store sensitive data in GitHub Secrets, not in code

## Monitoring

After deployment, monitor your services:

```bash
# View logs
docker compose logs -f

# Check resource usage
docker stats

# View service health
docker compose ps
```

## Rollback

To rollback to a previous version:

```bash
# On the VM
cd $VM_DEPLOY_PATH
git checkout <previous-commit-hash>
./deploy.sh
```

Or use Docker Compose to restart with previous images if they're still available.
