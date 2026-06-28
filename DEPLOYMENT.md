# CollabCRDT - Deployment Guide

Complete instructions for deploying CollabCRDT to production on Render, AWS, Docker, or Kubernetes.

---

## 🚀 Quick Start: Render (Recommended)

**Fastest way to deploy: 5 minutes, $0/month starting cost**

### Prerequisites
- GitHub account with repo access
- Render account (free tier available at https://render.com)

### Steps

1. **Push code to GitHub**
   ```bash
   git add .
   git commit -m "Ready for production"
   git push origin main
   ```

2. **Go to Render Dashboard**
   - Visit https://dashboard.render.com
   - Click "New +" → "Web Service"
   - Connect GitHub account
   - Select `collab-crdt` repository

3. **Configure Backend Service**
   - Name: `collab-crdt-backend`
   - Environment: `Python 3`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
   - Plan: `Free` (or `Starter $7/month` for production)

4. **Configure Frontend Service**
   - Name: `collab-crdt-frontend`
   - Environment: `Node`
   - Build command: `npm install && npm run build`
   - Start command: `npm run preview` or use static site
   - Plan: `Free`

5. **Set Environment Variables**
   
   **Backend (.env)**
   ```
   DEBUG=false
   ALLOWED_ORIGINS=https://collab-crdt.onrender.com
   DATABASE_URL=postgresql://user:pass@db.render.com/db
   ```
   
   **Frontend (.env)**
   ```
   VITE_WS_URL=wss://collab-crdt-api.onrender.com/ws/
   VITE_API_URL=https://collab-crdt-api.onrender.com
   ```

6. **Deploy**
   - Click "Create Web Service"
   - Render auto-deploys from GitHub
   - Your app is live! 🎉

### URLs After Deployment
```
Frontend:  https://collab-crdt.onrender.com
Backend:   https://collab-crdt-api.onrender.com
WebSocket: wss://collab-crdt-api.onrender.com/ws/
```

### Monitoring
- View logs: https://dashboard.render.com → Select service → Logs
- Check status: Status page shows "Live"
- Free tier: App sleeps after 15 min of inactivity (restart on next request)

---

## 🐳 Docker Compose (Local or VPS)

### Prerequisites
- Docker & Docker Compose installed
- Linux/Mac or Windows with WSL2
- Domain name (optional, for production)

### Quick Start

```bash
# Clone repo
git clone https://github.com/laxmivadthyavath99/collab-crdt.git
cd collab-crdt

# Configure environment
cp .env.development .env.production
# Edit .env.production with your settings

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose ps
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Configuration

Create `.env.production`:
```ini
# Backend
DEBUG=false
APP_VERSION=1.0.0
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=https://yourdomain.com
MAX_ROOMS=500
MAX_CLIENTS_PER_ROOM=50
DOCUMENT_TTL_SECONDS=7200

# Database (optional)
DATABASE_URL=postgresql://user:password@postgres:5432/collab_crdt
REDIS_URL=redis://redis:6379/0

# Frontend
VITE_WS_URL=wss://yourdomain.com/ws/
VITE_API_URL=https://yourdomain.com/api
```

### Docker Compose Files

**docker-compose.prod.yml** (included):
```yaml
version: '3.8'
services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DEBUG=false
      - DATABASE_URL=${DATABASE_URL}
    restart: always

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: always
```

### Enable SSL/TLS

Add Certbot for automatic HTTPS:

```bash
# Install Certbot
apt-get install certbot python3-certbot-nginx -y

# Generate certificate
certbot certonly --standalone -d yourdomain.com

# Update Nginx config
# Add to frontend/nginx.conf:
server {
    listen 443 ssl http2;
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ...
}

# Auto-renew
certbot renew --dry-run
```

### Monitoring & Logs

```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f backend
docker-compose logs -f frontend

# Check resource usage
docker stats

# Restart services
docker-compose restart backend
docker-compose restart frontend

# Stop and remove
docker-compose down -v
```

---

## ☁️ AWS Deployment

### Option 1: ECS (Elastic Container Service)

**Best for:** Production with auto-scaling

#### Prerequisites
- AWS Account
- AWS CLI configured
- ECR (Elastic Container Registry) access

#### Setup Steps

1. **Create ECR Repositories**
   ```bash
   aws ecr create-repository --repository-name collab-crdt-backend
   aws ecr create-repository --repository-name collab-crdt-frontend
   ```

2. **Build and Push Images**
   ```bash
   # Get login token
   aws ecr get-login-password --region us-east-1 | \
     docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com

   # Build and push
   docker build -t collab-crdt-backend ./backend
   docker tag collab-crdt-backend:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/collab-crdt-backend:latest
   docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/collab-crdt-backend:latest

   # Same for frontend
   docker build -t collab-crdt-frontend ./frontend
   docker tag collab-crdt-frontend:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/collab-crdt-frontend:latest
   docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/collab-crdt-frontend:latest
   ```

3. **Create ECS Cluster**
   ```bash
   aws ecs create-cluster --cluster-name collab-crdt
   ```

4. **Create Task Definitions**
   
   **backend-task.json:**
   ```json
   {
     "family": "collab-crdt-backend",
     "networkMode": "awsvpc",
     "requiresCompatibilities": ["FARGATE"],
     "cpu": "256",
     "memory": "512",
     "containerDefinitions": [
       {
         "name": "backend",
         "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/collab-crdt-backend:latest",
         "portMappings": [
           {
             "containerPort": 8000,
             "hostPort": 8000,
             "protocol": "tcp"
           }
         ],
         "environment": [
           {
             "name": "DEBUG",
             "value": "false"
           },
           {
             "name": "ALLOWED_ORIGINS",
             "value": "https://yourdomain.com"
           }
         ],
         "logConfiguration": {
           "logDriver": "awslogs",
           "options": {
             "awslogs-group": "/ecs/collab-crdt",
             "awslogs-region": "us-east-1",
             "awslogs-stream-prefix": "ecs"
           }
         }
       }
     ]
   }
   ```

   Register:
   ```bash
   aws ecs register-task-definition --cli-input-json file://backend-task.json
   ```

5. **Create Service**
   ```bash
   aws ecs create-service \
     --cluster collab-crdt \
     --service-name collab-crdt-backend \
     --task-definition collab-crdt-backend:1 \
     --desired-count 2 \
     --launch-type FARGATE \
     --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
   ```

6. **Set Up Load Balancer**
   ```bash
   aws elbv2 create-load-balancer \
     --name collab-crdt-alb \
     --subnets subnet-xxx subnet-yyy \
     --security-groups sg-xxx \
     --scheme internet-facing \
     --type application
   ```

#### Cost Estimate
- ECS Fargate: ~$50-150/month
- ALB: ~$16/month
- Data transfer: ~$0.02/GB
- **Total: ~$100-200/month for production**

### Option 2: Elastic Beanstalk (Simpler)

**Best for:** Quick deployment without DevOps expertise

```bash
# Install EB CLI
pip install awsebcli

# Initialize
eb init -p docker collab-crdt

# Create environment
eb create collab-crdt-prod

# Deploy
eb deploy

# View logs
eb logs

# Monitor
eb status
```

#### Cost Estimate
- EC2: ~$10-30/month
- Data transfer: ~$0.02/GB
- **Total: ~$15-50/month**

---

## ☸️ Kubernetes Deployment

**Best for:** Enterprise with complex requirements

### Prerequisites
- kubectl installed
- Kubernetes cluster (EKS, GKE, AKS)
- Docker images pushed to registry

### Deployment Files

**deployment.yaml:**
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: collab-crdt

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: collab-crdt-backend
  namespace: collab-crdt
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: your-registry/collab-crdt-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DEBUG
          value: "false"
        - name: ALLOWED_ORIGINS
          value: "https://yourdomain.com"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /api/health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10

---
apiVersion: v1
kind: Service
metadata:
  name: collab-crdt-backend-service
  namespace: collab-crdt
spec:
  type: LoadBalancer
  selector:
    app: backend
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: collab-crdt-frontend
  namespace: collab-crdt
spec:
  replicas: 3
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
      - name: frontend
        image: your-registry/collab-crdt-frontend:latest
        ports:
        - containerPort: 80
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "256Mi"
            cpu: "200m"

---
apiVersion: v1
kind: Service
metadata:
  name: collab-crdt-frontend-service
  namespace: collab-crdt
spec:
  type: LoadBalancer
  selector:
    app: frontend
  ports:
  - protocol: TCP
    port: 80
    targetPort: 80

---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: collab-crdt-ingress
  namespace: collab-crdt
spec:
  ingressClassName: nginx
  rules:
  - host: yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: collab-crdt-frontend-service
            port:
              number: 80
      - path: /api/
        pathType: Prefix
        backend:
          service:
            name: collab-crdt-backend-service
            port:
              number: 80
      - path: /ws/
        pathType: Prefix
        backend:
          service:
            name: collab-crdt-backend-service
            port:
              number: 80
```

**Deploy:**
```bash
# Apply manifests
kubectl apply -f deployment.yaml

# Check status
kubectl get pods -n collab-crdt
kubectl get services -n collab-crdt

# View logs
kubectl logs -n collab-crdt deployment/collab-crdt-backend

# Scale
kubectl scale deployment collab-crdt-backend -n collab-crdt --replicas=5

# Update image
kubectl set image deployment/collab-crdt-backend -n collab-crdt \
  backend=your-registry/collab-crdt-backend:v2
```

### Cost Estimate (AWS EKS)
- EKS cluster: ~$73/month
- EC2 nodes (3x t3.small): ~$70/month
- Data transfer: ~$0.02/GB
- **Total: ~$150-200/month**

---

## 🔒 Security Checklist

### Before Production

- [ ] **Change default credentials**
  ```bash
  # Backend
  DEBUG=false  # Never true in prod
  ALLOWED_ORIGINS=https://yourdomain.com  # Not "*"
  
  # Database passwords
  DATABASE_URL=postgresql://prod_user:STRONG_PASSWORD@prod.db.com/db
  ```

- [ ] **Enable HTTPS/WSS**
  ```nginx
  # nginx.conf
  server {
    listen 443 ssl http2;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
  }
  ```

- [ ] **Set secure headers**
  ```nginx
  add_header X-Content-Type-Options nosniff;
  add_header X-Frame-Options DENY;
  add_header X-XSS-Protection "1; mode=block";
  add_header Referrer-Policy "strict-origin-when-cross-origin";
  ```

- [ ] **Enable authentication**
  - Implement JWT tokens
  - Add user registration/login
  - Protect REST endpoints

- [ ] **Rate limiting**
  ```nginx
  limit_req_zone $binary_remote_addr zone=general:10m rate=10r/s;
  limit_req zone=general burst=20;
  ```

- [ ] **Input validation**
  ```python
  # backend/app/core/validation.py
  from pydantic import BaseModel, validator
  
  class RoomCreate(BaseModel):
    name: str
    
    @validator('name')
    def name_alphanumeric(cls, v):
      assert v.isalnum(), 'Room name must be alphanumeric'
      return v
  ```

- [ ] **Database security**
  - Use strong passwords
  - Enable SSL connections
  - Restrict network access
  - Regular backups

- [ ] **Monitoring & logging**
  - Enable CloudWatch/DataDog
  - Alert on errors
  - Track unusual activity
  - Archive logs

### Ongoing

- [ ] Update dependencies monthly
- [ ] Patch security vulnerabilities
- [ ] Rotate API keys quarterly
- [ ] Review access logs
- [ ] Test disaster recovery

---

## 📊 Monitoring & Observability

### Health Checks

```bash
# API health
curl https://yourdomain.com/api/health
# Response: {"status": "ok", "service": "CollabCRDT Backend"}

# WebSocket test
wscat -c wss://yourdomain.com/ws/test-room?username=testuser&color=%234A90E2
# Should connect and show "Connected"
```

### Logs

**Render:**
```
Dashboard → Logs tab → Stream in real-time
```

**Docker:**
```bash
docker-compose logs -f backend --tail 100
docker-compose logs -f frontend --tail 100
```

**Kubernetes:**
```bash
kubectl logs -f deployment/collab-crdt-backend -n collab-crdt
kubectl logs -f deployment/collab-crdt-frontend -n collab-crdt
```

### Metrics

**Backend Metrics** (at `/metrics`):
```
# Connection count
collab_crdt_connections_total
collab_crdt_active_connections

# Message metrics
collab_crdt_messages_received_total
collab_crdt_messages_sent_total

# Latency
collab_crdt_sync_latency_ms

# Errors
collab_crdt_errors_total
```

**Dashboard:**
```
Prometheus → Grafana (optional)
Or Render built-in metrics
```

### Alerts

**Set up alerts for:**
- Service down (HTTP 5xx errors)
- High latency (sync > 500ms)
- High error rate (> 1% of messages)
- Memory usage (> 80%)
- CPU usage (> 80%)
- Disk usage (> 90%)

---

## 🔄 CI/CD Pipeline

### GitHub Actions

**.github/workflows/deploy.yml:**
```yaml
name: Deploy to Render

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Run tests
      run: |
        cd backend
        pip install -r requirements.txt
        pytest tests/ -v
    
    - name: Deploy to Render
      run: |
        curl https://api.render.com/deploy/srv-${{ secrets.RENDER_SERVICE_ID }}?key=${{ secrets.RENDER_API_KEY }}
```

### Manual Deployment

```bash
# 1. Test locally
docker-compose up
# Test http://localhost

# 2. Commit and push
git add .
git commit -m "Deploy v1.2.0"
git push origin main

# 3. Render auto-deploys (or manual trigger)
curl -X POST https://api.render.com/deploy/srv-xxx

# 4. Verify
curl https://yourdomain.com/api/health
```

---

## 🐛 Troubleshooting

### "WebSocket connection failed"

**Check:**
```bash
# 1. Frontend env var
grep VITE_WS_URL frontend/.env
# Should be wss:// (secure), not ws://

# 2. CORS headers
curl -H "Origin: https://yourdomain.com" https://yourdomain.com/api/health
# Should have Access-Control-Allow-Origin

# 3. Nginx config
docker exec collab-frontend cat /etc/nginx/conf.d/default.conf
# Should proxy /ws/ to backend:8000
```

### "Service unavailable (503)"

**Check:**
```bash
# 1. Container health
docker ps
# Should show all containers as "Up"

# 2. Backend logs
docker logs collab-backend
# Look for errors

# 3. Network connectivity
docker network inspect bridge
# Should show both containers connected
```

### "Out of memory"

**Solution:**
```bash
# Increase limits in docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 1G  # Increase from 512MB

# Then restart
docker-compose down && docker-compose up -d
```

### "Database connection refused"

**Check:**
```bash
# 1. Database credentials
echo $DATABASE_URL
# Format: postgresql://user:pass@host:5432/db

# 2. Test connection
psql $DATABASE_URL -c "SELECT 1"

# 3. Network access
ping <database_host>
```

---

## 📈 Performance Tuning

### Frontend Optimization

```js
// Vite config
export default {
  build: {
    minify: 'terser',
    sourcemap: false,  // Disable in prod
    rollupOptions: {
      output: {
        manualChunks: {
          'monaco': ['monaco-editor'],
          'yjs': ['yjs', 'y-websocket']
        }
      }
    }
  }
}
```

### Backend Optimization

```python
# main.py
app = FastAPI(
    title="CollabCRDT",
    docs_url="/api/docs",  # Disable in prod
    redoc_url=None,
    openapi_url="/api/openapi.json"
)

# Use faster JSON encoder
from ujson import json as ujson
app.json_encoder = ujson.JSONEncoder
```

### Caching

```nginx
# nginx.conf
location ~* \.(js|css|png|jpg|jpeg|gif|ico)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

---

## 🚀 Rollback Plan

### If deployment fails:

**Render:**
```
Dashboard → Deployments → Previous version → Redeploy
```

**Docker:**
```bash
# Revert to previous image
docker-compose down
git revert HEAD
docker-compose up -d
```

**Kubernetes:**
```bash
kubectl rollout history deployment/collab-crdt-backend -n collab-crdt
kubectl rollout undo deployment/collab-crdt-backend -n collab-crdt
```

---

## 📞 Support & Documentation

### Useful Links
- Render Docs: https://render.com/docs
- AWS ECS: https://docs.aws.amazon.com/ecs/
- Kubernetes: https://kubernetes.io/docs/
- Docker: https://docs.docker.com/
- FastAPI: https://fastapi.tiangolo.com/
- React: https://react.dev/

### Getting Help
- GitHub Issues: https://github.com/laxmivadthyavath99/collab-crdt/issues
- Discord: (add link)
- Email: laxmi.aitech@gmail.com

---

**Last Updated:** June 27, 2026
**Recommended:** Start with Render for simplicity, scale to Kubernetes as needed.
