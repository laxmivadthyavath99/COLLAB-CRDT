# Phase 4: Deployment Guide

This guide covers deploying CollabCRDT to production using Render, AWS, or Docker Compose.

---

## Quick Start: Local Docker

```bash
# Development (hot reload)
docker-compose up

# Production (optimized)
docker-compose -f docker-compose.prod.yml up
```

Open **http://localhost** in your browser.

---

## 1. Render Deployment (Recommended for MVP)

**Pros:** Free tier available, zero-config, automatic HTTPS, Git-based deploys.

### Step 1: Connect GitHub

1. Go to [https://dashboard.render.com](https://dashboard.render.com)
2. Click **New +** → **Web Service**
3. Connect your GitHub repo
4. Select the repository

### Step 2: Configure from render.yaml

Render will auto-detect `render.yaml` at the root. It defines:
- **Backend service:** Python 3.11, FastAPI on port 8000
- **Frontend service:** Static site, built with `npm run build`
- **Health checks:** Both services monitored

### Step 3: Set Environment Variables

In the Render dashboard, go to **Environment** for each service:

**Backend service:**
```
DEBUG=false
ALLOWED_ORIGINS=https://collab-crdt-frontend.onrender.com
```

**Frontend service:**
```
VITE_WS_URL=https://collab-crdt-api.onrender.com
VITE_API_URL=https://collab-crdt-api.onrender.com
```

### Step 4: Deploy

Click **Deploy**. Watch the build logs. Render will:
1. Build the Docker images
2. Run health checks
3. Roll out with zero downtime

**URLs after deployment:**
- Frontend: `https://collab-crdt-frontend.onrender.com`
- Backend API: `https://collab-crdt-api.onrender.com`
- WebSocket: `wss://collab-crdt-api.onrender.com/ws/...`

---

## 2. AWS ECS Deployment (Production at Scale)

**Pros:** Full control, auto-scaling, load balancing, monitoring, enterprise-grade.

### Prerequisites

- AWS account with sufficient permissions
- AWS CLI v2 installed and configured
- Docker images pushed to ECR

### Step 1: Build & Push Docker Images

```bash
# Log in to your AWS account
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t collab-crdt-backend:latest ./backend
docker tag collab-crdt-backend:latest ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:backend-latest
docker push ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:backend-latest

# Repeat for frontend
docker build -t collab-crdt-frontend:latest ./frontend
docker tag collab-crdt-frontend:latest ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:frontend-latest
docker push ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:frontend-latest
```

### Step 2: Deploy CloudFormation Stack

```bash
aws cloudformation create-stack \
  --stack-name collab-crdt-prod \
  --template-body file://.aws/cloudformation.yaml \
  --parameters \
    ParameterKey=Environment,ParameterValue=prod \
    ParameterKey=BackendImageUri,ParameterValue=ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:backend-latest \
    ParameterKey=FrontendImageUri,ParameterValue=ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/collab-crdt:frontend-latest \
  --capabilities CAPABILITY_IAM
```

### Step 3: Monitor Stack Creation

```bash
aws cloudformation describe-stacks --stack-name collab-crdt-prod

# Watch logs
aws logs tail /ecs/collab-crdt-backend-prod --follow
```

### Step 4: Get Load Balancer URL

```bash
aws cloudformation describe-stacks --stack-name collab-crdt-prod \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerDNS`].OutputValue' \
  --output text
```

Open that URL in your browser.

---

## 3. GitHub Actions CI/CD

The `.github/workflows/ci-cd.yml` pipeline:

1. **On every push to `develop`:**
   - Run Python tests (`pytest`)
   - Run TypeScript build (`npm run build`)
   - Build Docker images (cache layers)

2. **On merge to `main`:**
   - All checks from above
   - Build & push images to ghcr.io
   - Trigger Render deployment
   - Run benchmarks
   - Health check deployment

### Setup GitHub Secrets

For Render auto-deploy:
- `RENDER_SERVICE_ID` — your Render backend service ID (find in URL: `srv-xxxxxxx`)
- `RENDER_API_KEY` — generate in Render dashboard under Account → API Keys

For AWS auto-deploy (optional):
- `AWS_ACCOUNT_ID`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

---

## Environment Files

- `.env.development` — local dev (DEBUG=true, localhost)
- `.env.staging` — staging server
- `.env.production` — production server

Load with:
```bash
source .env.production  # or .staging / .development
docker-compose -f docker-compose.prod.yml up
```

---

## Health Checks

All deployments include health checks:

```bash
# Backend
curl https://collab-crdt-api.onrender.com/api/health
# Response: {"status": "ok", "service": "CollabCRDT Backend"}

# Frontend
curl https://collab-crdt.onrender.com/
# Response: 200 OK (index.html)
```

---

## Monitoring & Logs

### Render Dashboard
- Go to **Logs** tab for real-time logs
- Go to **Metrics** for CPU/memory/network

### AWS CloudWatch
```bash
aws logs tail /ecs/collab-crdt-backend-prod --follow
aws logs tail /ecs/collab-crdt-frontend-prod --follow
```

---

## Scaling

### Render
- Go to **Environment** → **Plan** to upgrade CPU/memory
- Auto-scaling is handled by Render (paid plans)

### AWS
Update the CloudFormation stack:
```bash
aws ecs update-service \
  --cluster collab-crdt-prod \
  --service collab-crdt-backend-prod \
  --desired-count 5
```

---

## Troubleshooting

### WebSocket connection fails
- Check CORS headers in backend logs
- Verify `ALLOWED_ORIGINS` env var matches frontend domain
- Ensure frontend uses correct `VITE_WS_URL`

### High latency
- Increase container resources (Render: upgrade plan; AWS: update CloudFormation)
- Check network logs for slow queries
- Run `GET /api/analysis/benchmark` to profile conflict detector

### Out of memory
- Increase `--memory` in docker-compose.prod.yml
- On AWS: update CloudFormation Memory parameter

---

## Next Steps (Phase 5)

- Add Redis for session persistence
- Add PostgreSQL for document history
- Set up Sentry for error tracking
- Add datadog/prometheus for metrics
- Configure WAF (Web Application Firewall)
- Set up CDN for frontend assets

---

## Cost Estimates (as of June 2026)

| Platform | Free Tier | Entry Plan |
|----------|-----------|-----------|
| **Render** | Backend (free tier), Frontend (static) | $20/mo backend + $10/mo bandwidth |
| **AWS ECS** | 750h/mo free tier (1st year) | ~$50–100/mo after free tier |

Render is recommended for MVP/early stage; AWS for production with >1000 DAU.
