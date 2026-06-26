# Phase 4 for Windows — Commands You Can Copy-Paste

## Quick Reference

```batch
REM Run validation
phase4\scripts\validate-deployment.bat

REM Build Docker images
phase4\scripts\build-docker.bat

REM Test locally
phase4\scripts\test-local.bat

REM Deploy to Render
set RENDER_API_KEY=your_api_key
phase4\scripts\deploy-render.bat

REM Deploy to AWS
aws configure
phase4\scripts\deploy-aws.bat
```

---

## Step 1: Validate Setup (2 min)

**Run this first:**
```batch
phase4\scripts\validate-deployment.bat
```

**Expected output:**
```
CollabCRDT Deployment Validation
==================================
[OK] README.md
[OK] docker-compose.yml
...
[SUCCESS] All checks passed! Ready to deploy.
```

**If validation fails:**
- Install Docker Desktop: https://www.docker.com/products/docker-desktop
- Install Python 3: https://www.python.org/downloads/
- Install Node.js: https://nodejs.org/

---

## Step 2: Build Docker Images (6 min)

**Run:**
```batch
phase4\scripts\build-docker.bat
```

**Expected output:**
```
[1/4] Building backend...
[OK] Backend built
[2/4] Building frontend...
[OK] Frontend built
[3/4] Validating docker-compose...
[OK] docker-compose.yml valid
[4/4] Image information:
collab-crdt-backend:latest    ...
collab-crdt-frontend:latest   ...

[SUCCESS] All Docker builds successful!
```

---

## Step 3: Test Locally (3 min)

**Run:**
```batch
phase4\scripts\test-local.bat
```

**Expected output:**
```
[1/5] Starting services...
[2/5] Waiting for services...
[3/5] Testing endpoints...
[OK] Health check (HTTP 200)
[OK] Room creation
[OK] Conflict detection
[OK] Frontend
[4/5] Stopping services...
[5/5] Test complete

[SUCCESS] All tests passed! Ready to deploy.
```

---

## Step 4: Deploy (Choose One)

### Option A: Render (Easiest, 5 min)

**Step 1 — Set API key:**
```batch
set RENDER_API_KEY=your_api_key
```

Get API key from: https://dashboard.render.com/account

**Step 2 — Deploy:**
```batch
phase4\scripts\deploy-render.bat
```

You'll be prompted for:
- Backend service ID (find in https://dashboard.render.com/services)
- Frontend service ID

**Step 3 — Access:**
```
Frontend: https://collab-crdt.onrender.com
API: https://collab-crdt-api.onrender.com/docs
```

---

### Option B: AWS (15 min)

**Step 1 — Configure AWS:**
```batch
aws configure
```

Enter:
- Access Key ID: (from AWS console)
- Secret Access Key: (from AWS console)
- Default region: us-east-1

**Step 2 — Deploy:**
```batch
phase4\scripts\deploy-aws.bat
```

**Step 3 — Get your URL:**
```batch
aws cloudformation describe-stacks ^
  --stack-name collab-crdt-prod ^
  --query "Stacks[0].Outputs[0].OutputValue" ^
  --output text
```

---

### Option C: Kubernetes (10 min)

**Step 1 — Connect to cluster:**
```batch
kubectl config use-context your-cluster-name
```

**Step 2 — Deploy:**
```batch
kubectl apply -f .aws\kubernetes.yaml
```

**Step 3 — Get URL:**
```batch
kubectl get svc -n collab-crdt frontend-service
```

---

## Raw Commands (If Scripts Don't Work)

### Build Backend
```batch
docker build -t collab-crdt-backend:latest ./backend
```

### Build Frontend
```batch
docker build -t collab-crdt-frontend:latest ./frontend
```

### Run Locally (Dev)
```batch
docker-compose up
REM Open http://localhost in browser
```

### Run Locally (Prod)
```batch
docker-compose -f docker-compose.prod.yml up
REM Open http://localhost in browser
```

### Test Backend Health
```batch
curl http://localhost:8000/api/health
```

### Create a Room
```batch
curl -X POST http://localhost:8000/api/rooms ^
  -H "Content-Type: application/json" ^
  -d "{\"room_id\":\"test\",\"document_name\":\"test.py\"}"
```

### Test Conflict Detection
```batch
curl -X POST http://localhost:8000/api/analysis/ ^
  -H "Content-Type: application/json" ^
  -d "{\"source\":\"def foo():\n    pass\ndef foo():\n    return 1\"}"
```

---

## Troubleshooting

### Docker not found
```batch
REM Check if Docker is installed
where docker

REM If not found, install from:
REM https://www.docker.com/products/docker-desktop
```

### curl not found
```batch
REM curl is built-in to Windows 10+
REM For Windows 7/8, install Git Bash:
REM https://git-scm.com/download/win
```

### docker-compose not found
```batch
REM Should be installed with Docker Desktop
REM If not, run:
pip install docker-compose
```

### WebSocket connection fails after deploy
```batch
REM Check environment variables on cloud platform:
REM   ALLOWED_ORIGINS must match your domain
REM   VITE_WS_URL must be correct (wss://... for HTTPS)
```

### Port 8000 already in use
```batch
REM Stop the existing service:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

REM Or use a different port:
docker-compose -f docker-compose.yml -e PORT=8001 up
```

---

## Batch File vs PowerShell vs Bash

| Tool | File | Command |
|------|------|---------|
| **Windows CMD** (easiest) | `.bat` | `phase4\scripts\validate-deployment.bat` |
| **PowerShell** | `.ps1` | `powershell -ExecutionPolicy Bypass -File phase4\scripts\validate-deployment.ps1` |
| **Git Bash** (your current) | `.sh` | `bash phase4/scripts/validate-deployment.sh` |

**Use batch files (.bat) on Windows — they're the simplest.**

---

## Environment Variables (Windows)

### Set temporarily (current session only)
```batch
set DEBUG=false
set ALLOWED_ORIGINS=https://collab-crdt.onrender.com
```

### Set permanently (all sessions)
```batch
setx DEBUG false
setx ALLOWED_ORIGINS https://collab-crdt.onrender.com
REM Restart terminal for changes to take effect
```

### View all variables
```batch
set | findstr collab
```

---

## Common Workflows

### Develop locally
```batch
REM Terminal 1: Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py

REM Terminal 2: Frontend
cd frontend
npm install
npm run dev

REM Terminal 3: Test (optional)
curl http://localhost:8000/api/health
curl http://localhost:5173
```

### Deploy to Render
```batch
REM 1. Validate
phase4\scripts\validate-deployment.bat

REM 2. Test
phase4\scripts\test-local.bat

REM 3. Push to GitHub
git add .
git commit -m "Deploy to Render"
git push origin main

REM 4. Render auto-deploys (watch dashboard)
REM https://dashboard.render.com/services
```

### Deploy to AWS
```batch
REM 1. Validate
phase4\scripts\validate-deployment.bat

REM 2. Configure AWS
aws configure

REM 3. Deploy
phase4\scripts\deploy-aws.bat

REM 4. Monitor
aws logs tail /ecs/collab-crdt-backend-prod --follow
```

---

## Next Steps

1. **Run validation:** `phase4\scripts\validate-deployment.bat`
2. **Build images:** `phase4\scripts\build-docker.bat`
3. **Test locally:** `phase4\scripts\test-local.bat`
4. **Choose platform** (Render, AWS, or K8s)
5. **Deploy:** Run the appropriate batch file
6. **Access your app:** Use the URLs provided

**Total time: 15-25 minutes**

---

## Phase 4 Files for Windows

```
scripts/
├── validate-deployment.bat    ← Start here
├── build-docker.bat           ← Then here
├── test-local.bat             ← Then here
├── deploy-render.bat          ← Deploy to Render
└── deploy-aws.bat             ← Deploy to AWS

(also have .sh versions for bash if needed)
```

All batch files are ready to use. Just run them!

**Ready to deploy? Start with validation:**
```batch
phase4\scripts\validate-deployment.bat
```

Go! 🚀
