# Quick CI/CD Setup Guide

## Step-by-Step Setup

### Step 1: Prepare Your VM

1. **SSH into your VM**:
   ```bash
   ssh user@your-vm-ip
   ```

2. **Install Docker and Docker Compose**:
   ```bash
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Install Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose
   
   # Add your user to docker group
   sudo usermod -aG docker $USER
   newgrp docker  # Apply group changes
   ```

3. **Create deployment directory**:
   ```bash
   sudo mkdir -p /opt/data-ml-pipeline
   sudo chown $USER:$USER /opt/data-ml-pipeline
   ```

4. **Verify Docker installation**:
   ```bash
   docker --version
   docker compose version
   ```

### Step 2: Generate SSH Key for GitHub Actions

1. **On your local machine, generate a new SSH key** (if you don't have one for this purpose):
   ```bash
   ssh-keygen -t rsa -b 4096 -C "github-actions-deploy" -f ~/.ssh/github_actions_deploy
   ```

2. **Copy the public key to your VM**:
   ```bash
   ssh-copy-id -i ~/.ssh/github_actions_deploy.pub user@your-vm-ip
   ```

3. **Test the connection**:
   ```bash
   ssh -i ~/.ssh/github_actions_deploy user@your-vm-ip
   ```

### Step 3: Configure GitHub Secrets

1. **Go to your GitHub repository**
2. **Navigate to**: Settings → Secrets and variables → Actions
3. **Click "New repository secret"** and add each of the following:

   | Secret Name | Value | How to Get |
   |------------|-------|------------|
   | `VM_HOST` | Your VM IP or hostname | `192.168.1.100` or `vm.example.com` |
   | `VM_USER` | SSH username | Usually `ubuntu`, `deploy`, or your username |
   | `VM_SSH_PRIVATE_KEY` | Private key content | `cat ~/.ssh/github_actions_deploy` (copy entire output) |
   | `VM_DEPLOY_PATH` | Deployment path on VM | `/opt/data-ml-pipeline` |

   **Important**: For `VM_SSH_PRIVATE_KEY`, copy the ENTIRE content of the private key file, including:
   ```
   -----BEGIN OPENSSH PRIVATE KEY-----
   ... (all the content) ...
   -----END OPENSSH PRIVATE KEY-----
   ```

### Step 4: Test the Workflow

1. **Push to main branch** (or create a test branch):
   ```bash
   git add .
   git commit -m "Add CI/CD pipeline"
   git push origin main
   ```

2. **Check GitHub Actions**:
   - Go to your repository on GitHub
   - Click on "Actions" tab
   - You should see the workflow running

3. **Monitor the deployment**:
   - Watch the workflow logs in real-time
   - Check for any errors

### Step 5: Verify Deployment

1. **SSH into your VM**:
   ```bash
   ssh user@your-vm-ip
   ```

2. **Check running containers**:
   ```bash
   cd /opt/data-ml-pipeline
   docker compose ps
   ```

3. **Check service logs**:
   ```bash
   docker compose logs --tail=50
   ```

4. **Access services**:
   - Airflow: `http://your-vm-ip:8080`
   - MLflow: `http://your-vm-ip:5000`

## Troubleshooting

### Issue: SSH Connection Failed

**Solution**:
```bash
# Test SSH connection manually
ssh -v -i ~/.ssh/github_actions_deploy user@your-vm-ip

# Check if key is correct
cat ~/.ssh/github_actions_deploy

# Verify public key is on VM
ssh user@your-vm-ip "cat ~/.ssh/authorized_keys"
```

### Issue: Permission Denied

**Solution**:
```bash
# On VM, check permissions
ls -la ~/.ssh/
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys
```

### Issue: Docker Permission Denied

**Solution**:
```bash
# Add user to docker group
sudo usermod -aG docker $USER
# Log out and log back in, or:
newgrp docker
```

### Issue: Port Already in Use

**Solution**:
```bash
# Find what's using the port
sudo lsof -i :8080
sudo lsof -i :5000

# Stop conflicting services
sudo systemctl stop <service-name>
```

### Issue: Deployment Script Not Found

**Solution**:
```bash
# Make sure deploy.sh is in the repository and executable
chmod +x deploy.sh
git add deploy.sh
git commit -m "Add deployment script"
git push
```

## Manual Deployment (Alternative)

If you prefer to deploy manually without CI/CD:

```bash
# On your local machine
rsync -avz --exclude '.git' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  ./ user@vm-ip:/opt/data-ml-pipeline

# SSH into VM
ssh user@vm-ip
cd /opt/data-ml-pipeline
./deploy.sh
```

## Next Steps

1. ✅ Set up GitHub Secrets
2. ✅ Test the workflow
3. ✅ Monitor first deployment
4. ✅ Set up environment variables on VM (create `.env` file)
5. ✅ Configure firewall rules if needed
6. ✅ Set up monitoring/alerting (optional)

## Security Checklist

- [ ] Use dedicated SSH key for CI/CD (not personal key)
- [ ] Restrict SSH access to specific IPs if possible
- [ ] Use a dedicated deployment user with minimal privileges
- [ ] Store sensitive data in GitHub Secrets, not in code
- [ ] Regularly rotate SSH keys and secrets
- [ ] Enable firewall and restrict ports
- [ ] Keep Docker and system updated

## Support

For detailed documentation, see: `.github/workflows/README.md`
