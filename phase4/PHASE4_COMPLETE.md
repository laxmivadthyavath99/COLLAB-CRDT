# Phase 4: Docker & Cloud Deployment — Complete Guide

**Status:** ✅ Production-ready  
**Last Updated:** June 2026

---

## Overview

Phase 4 covers containerization and deployment to three cloud platforms:
1. **Render** — Easiest, free tier available (recommended for MVP)
2. **AWS ECS** — Enterprise-grade, auto-scaling
3. **Kubernetes** — Most flexible, DevOps-heavy

**Quick reference:**

| Platform | Time | Cost | Effort | Best For |
|----------|------|------|--------|----------|
| Render | 5 min | $0-20/mo | ⭐ Easy | Startups, MVPs |
| AWS ECS | 15 min | $50-200/mo | ⭐⭐⭐ Medium | Production |
| Kubernetes | 10 min | $50-500/mo | ⭐⭐⭐⭐ Hard | Scale-ups |

---

## Files Provided

### Deployment Scripts (`scripts/`)

```
scripts/
├── build-docker.sh              # Build and validate images locally
├── validate-deployment.sh       # Pre-flight checklist
├── deploy-render.sh            # Deploy to Render
├── deploy-aws.sh               # Deploy to AWS ECS
└── test-local.sh               # Integration test with docker-compose
```

### Configuration Files

```
├── docker-compose.yml           # Dev (hot reload)
├── docker-compose.prod.yml      # Production
├── render.yaml                  # Render blueprint
├── .aws/cloudformation.yaml     # AWS ECS + ALB
├── .aws/kubernetes.yaml         # Kubernetes manifests
├── .env.development             # Dev env vars
├── .env.staging                 # Staging env vars
└── .env.production              # Production env vars
```

### CI/CD Pipeline

```
.github/workflows/
└── ci-cd.yml                    # Tests → Build → Deploy
```

---

## Pre-Deployment Checklist

**Run this first:**

```bash
chmod +x scripts/*.sh
./scripts/validate-deployment.sh
```

Expected output:
```
✓ All checks passed. Ready to deploy!
```

---

## Step 1: Local Testing

**Before deploying to cloud, test locally:**

```bash
./scripts/test-local.sh
```

This will:
1. Start docker-compose
2. Test all endpoints (health, rooms, analysis)
3. Verify conflict detection works
4. Test frontend loads
5. Stop services

Expected: All tests pass ✅

---

## Step 2: Build Docker Images

**Test Docker builds work:**

```bash
./scripts/build-docker.sh
```

Output:
```
✓ Backend built
✓ Frontend built
✓ docker-compose.yml valid
✓ docker-compose.prod.yml valid
```

---

## Step 3: Choose Your Platform

### Option A: Render (Recommended for MVP)

**Easiest option. Free tier available.**

#### Setup (5 minutes)

1. Push code to GitHub:
   ```bash
   git push origin main
   ```

2. Go to https://dashboard.render.com
3. Click **New** → **Web Service**
4. Connect your GitHub repo
5. Render auto-detects `render.yaml`
6. Review environment variables:
   - `DEBUG=false`
   - `ALLOWED_ORIGINS=https://collab-crdt.onrender.com`
7. Click **Deploy**

#### URLs after deployment

```
Frontend: https://collab-crdt.onrender.com
Backend API: https://collab-crdt-api.onrender.com
Docs: https://collab-crdt-api.onrender.com/docs
```

#### Or use the deploy script

```bash
export RENDER_API_KEY=your_api_key
./scripts/deploy-render.sh
```

---

### Option B: AWS ECS (For Production)

**Enterprise-grade. Full control.**

#### Prerequisites

```bash
# Install AWS CLI
pip install awscli

# Configure credentials
aws configure
# Enter: Access Key, Secret Key, Region (us-east-1)
```

#### Setup (15 minutes)

```bash
./scripts/deploy-aws.sh
```

Script will:
1. Push images to Amazon ECR
2. Create CloudFormation stack
3. Launch ECS services
4. Set up ALB load balancer
5. Wait for health checks
6. Output DNS name

#### Or manual deployment

```bash
# 1. Push images to ECR
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=us-east-1

aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

docker build -t collab-crdt-backend:latest ./backend
docker tag collab-crdt-backend:latest \
  $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest
docker push \
  $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest

# 2. Deploy CloudFormation
aws cloudformation create-stack \
  --stack-name collab-crdt-prod \
  --template-body file://.aws/cloudformation.yaml \
  --parameters \
    ParameterKey=Environment,ParameterValue=prod \
    ParameterKey=BackendImageUri,ParameterValue=$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest \
  --capabilities CAPABILITY_IAM

# 3. Wait for stack
aws cloudformation wait stack-create-complete \
  --stack-name collab-crdt-prod
```

#### Access

```bash
# Get load balancer DNS
aws cloudformation describe-stacks \
  --stack-name collab-crdt-prod \
  --query 'Stacks[0].Outputs[0].OutputValue' \
  --output text
```

---

### Option C: Kubernetes (DevOps-heavy)

**For teams with k8s experience.**

#### Prerequisites

```bash
# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/

# Install Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Connect to cluster (e.g., GKE)
gcloud container clusters get-credentials my-cluster
```

#### Deploy

```bash
# Create namespace and deploy
kubectl apply -f .aws/kubernetes.yaml

# Verify
kubectl get pods -n collab-crdt
kubectl get svc -n collab-crdt

# Port forward to test
kubectl port-forward -n collab-crdt svc/frontend-service 8080:80
# Open http://localhost:8080
```

---

## Step 4: Verify Deployment

### Health Checks

```bash
# Backend
curl https://collab-crdt-api.onrender.com/api/health

# Frontend
curl https://collab-crdt.onrender.com/

# Full API docs
curl https://collab-crdt-api.onrender.com/docs
```

### Monitor

**Render:**
- Dashboard: https://dashboard.render.com/services
- Logs: Click service → "Logs" tab

**AWS:**
```bash
aws logs tail /ecs/collab-crdt-backend-prod --follow
aws logs tail /ecs/collab-crdt-frontend-prod --follow
```

**Kubernetes:**
```bash
kubectl logs -n collab-crdt -l app=backend
kubectl logs -n collab-crdt -l app=frontend
```

---

## Troubleshooting

### WebSocket Connection Fails

**Problem:** Browser console shows `WebSocket error`

**Solution:** Check CORS and WebSocket URL
```bash
# Check ALLOWED_ORIGINS env var matches your domain
echo $ALLOWED_ORIGINS

# Check frontend env vars
echo $VITE_WS_URL
echo $VITE_API_URL
```

### Backend Container Won't Start

**Problem:** `docker logs` shows error

**Solution:** Check requirements
```bash
# Verify all dependencies install
docker build ./backend -t test
docker run test python -m pytest tests/
```

### Frontend Blank/404 Errors

**Problem:** Page loads but shows nothing

**Solution:** Check nginx config
```bash
# Inside frontend container:
cat /etc/nginx/conf.d/default.conf

# Should have SPA fallback:
# location / { try_files $uri $uri/ /index.html; }
```

### Out of Memory

**Problem:** Container crashes with OOM

**Solution:** Increase resources
- **Render:** Upgrade plan (Free → Starter)
- **AWS:** Update CloudFormation, increase `Memory` parameter
- **K8s:** Update `resources.limits.memory` in kubernetes.yaml

---

## Environment Variables

### Backend (.env.production)

```bash
DEBUG=false                                    # Disable debug logs
APP_VERSION=1.0.0
HOST=0.0.0.0                                   # Listen on all interfaces
PORT=8000
ALLOWED_ORIGINS=https://collab-crdt.onrender.com  # CORS whitelist
MAX_ROOMS=200                                  # Increase for scale
MAX_CLIENTS_PER_ROOM=50                       # Per-room connection limit
DOCUMENT_TTL_SECONDS=7200                      # 2-hour inactivity cleanup
DATABASE_URL=postgresql://...                  # Phase 5: For persistence
```

### Frontend (.env.production)

```bash
VITE_WS_URL=wss://collab-crdt-api.onrender.com      # WebSocket URL
VITE_API_URL=https://collab-crdt-api.onrender.com   # API base URL
```

---

## Scaling

### Render

1. Go to **Settings** → **Plan**
2. Click upgrade (Free → Starter, etc.)
3. Choose CPU + memory
4. Render redeploys automatically

### AWS ECS

```bash
# Increase task count
aws ecs update-service \
  --cluster collab-crdt-prod \
  --service collab-crdt-backend-prod \
  --desired-count 5
```

### Kubernetes

```bash
# Scale backend replicas
kubectl scale deployment backend --replicas=5 -n collab-crdt

# Auto-scaling (already configured in yaml):
# HPA will scale 2-10 replicas based on CPU/memory
```

---

## CI/CD Pipeline

**Automatic deployments on push:**

1. **On every push to `develop`:**
   - Run tests (pytest + npm build)
   - Build Docker images
   - Push to registry

2. **On merge to `main`:**
   - All above checks
   - Build & push images to ghcr.io
   - Trigger Render deployment
   - Run benchmarks
   - Health check

**Setup:**

1. Add GitHub secrets:
   - `RENDER_API_KEY` — from https://dashboard.render.com/account
   - `RENDER_SERVICE_ID` — backend service ID (srv-...)

2. Push to `main`:
   ```bash
   git push origin main
   ```

3. Watch deployment:
   - GitHub Actions: https://github.com/yourusername/collab-crdt/actions
   - Render: https://dashboard.render.com/services

---

## Cost Estimates (2026 Pricing)

| Service | Free Tier | Entry Plan | Notes |
|---------|-----------|-----------|-------|
| **Render** | ✅ Backend (0.5 CPU, 512MB, paused after 15 min inactivity) | $20/mo | Includes frontend static hosting |
| **AWS ECS** | ✅ 750h/mo (1st year only) | $50-100/mo | ALB + 2 tasks + data transfer |
| **Kubernetes (GKE)** | ❌ | $100/mo cluster + $0.10/hour nodes | Most expensive initially |
| **Bandwidth** | — | $0.12/GB out | All platforms charge similar |

**Recommendation:** Start with **Render free tier** for MVP; move to **AWS** if you hit 5000+ DAU.

---

## Monitoring & Observability

### Metrics Endpoints (Phase 5)

```bash
# Prometheus metrics
curl https://collab-crdt-api.onrender.com/metrics

# Dashboard (Phase 5)
https://collab-crdt.onrender.com/benchmarks
```

### Logs

**Render:**
```
Dashboard → Your service → Logs
```

**AWS:**
```bash
aws logs tail /ecs/collab-crdt-backend-prod --follow
```

**Kubernetes:**
```bash
kubectl logs -n collab-crdt -f deployment/backend
```

### Set Up Grafana (Optional)

1. Install Prometheus scraper
2. Point to `/metrics` endpoint
3. Create dashboards for:
   - WebSocket connections
   - Conflict detection rate
   - API latency
   - Database queries

---

## Rollback & Updates

### Render

```bash
Dashboard → Your service → Deployments → Click previous deployment → Redeploy
```

### AWS

```bash
# Update image
aws ecs update-service \
  --cluster collab-crdt-prod \
  --service collab-crdt-backend-prod \
  --force-new-deployment
```

### Kubernetes

```bash
# Rollback to previous version
kubectl rollout undo deployment/backend -n collab-crdt
```

---

## Security Checklist

- [ ] HTTPS enabled (all platforms provide this)
- [ ] `DEBUG=false` in production
- [ ] CORS whitelist set correctly
- [ ] Database credentials in secrets (not code)
- [ ] WebSocket WSS (secure) not WS (plaintext)
- [ ] Rate limiting enabled (optional, nice-to-have)
- [ ] Health checks configured
- [ ] Logs monitored for errors

---

## Next Steps

1. **Choose platform** → Render (easiest) or AWS (most control)
2. **Run validation** → `./scripts/validate-deployment.sh`
3. **Test locally** → `./scripts/test-local.sh`
4. **Deploy** → Use appropriate script or manual steps
5. **Verify** → Health checks + access frontend
6. **Monitor** → Watch logs for issues
7. **Iterate** → Update code → Push → Auto-deploy via CI/CD

---

## Support

If deployment fails:

1. Check logs (see platform-specific log commands above)
2. Run `./scripts/validate-deployment.sh` again
3. Verify environment variables are set correctly
4. Check firewall/VPC security groups allow traffic
5. Review error messages in deployment dashboard

---

**Phase 4 Status:** ✅ Complete  
**Ready to deploy:** Yes  
**Estimated deployment time:** 5-15 minutes (Render recommended)
