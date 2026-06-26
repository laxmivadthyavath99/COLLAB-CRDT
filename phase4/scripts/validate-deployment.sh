#!/bin/bash
# validate-deployment.sh - Pre-deployment checklist

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}CollabCRDT Deployment Validation${NC}"
echo "=================================="
echo ""

FAIL=0
PASS=0

# Helper functions
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $1 (missing)"
        ((FAIL++))
    fi
}

check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✓${NC} $1/"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $1/ (missing)"
        ((FAIL++))
    fi
}

check_command() {
    if command -v "$1" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $1 installed"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $1 not found (install before deploying)"
        ((FAIL++))
    fi
}

# 1. Required files
echo -e "${YELLOW}1. Required Files${NC}"
check_file "README.md"
check_file "DEPLOYMENT.md"
check_file "docker-compose.yml"
check_file "docker-compose.prod.yml"
check_file "render.yaml"
check_file ".env.production"
check_file ".env.staging"
check_file ".env.development"
check_file ".github/workflows/ci-cd.yml"
echo ""

# 2. Backend
echo -e "${YELLOW}2. Backend${NC}"
check_file "backend/requirements.txt"
check_file "backend/Dockerfile"
check_file "backend/run.py"
check_dir "backend/app"
check_dir "backend/tests"
echo ""

# 3. Frontend
echo -e "${YELLOW}3. Frontend${NC}"
check_file "frontend/package.json"
check_file "frontend/Dockerfile"
check_file "frontend/nginx.conf"
check_file "frontend/vite.config.ts"
check_dir "frontend/src"
echo ""

# 4. Cloud configs
echo -e "${YELLOW}4. Cloud Deployment Configs${NC}"
check_file ".aws/cloudformation.yaml"
check_file ".aws/kubernetes.yaml"
check_file "render.yaml"
echo ""

# 5. Documentation
echo -e "${YELLOW}5. Documentation${NC}"
check_file "docs/paper/PAPER.md"
check_file "PHASE5.md"
check_file "PROJECT_SUMMARY.md"
echo ""

# 6. Tools installed
echo -e "${YELLOW}6. Required Tools${NC}"
check_command "docker"
check_command "docker-compose"
check_command "python3"
check_command "node"
check_command "npm"
echo ""

# 7. Tests
echo -e "${YELLOW}7. Tests Passing${NC}"
if cd backend && python -m pytest tests/ -q 2>/dev/null; then
    echo -e "${GREEN}✓${NC} All tests passing"
    ((PASS++))
else
    echo -e "${RED}✗${NC} Tests failing (run: cd backend && python -m pytest tests/ -v)"
    ((FAIL++))
fi
cd - > /dev/null
echo ""

# 8. Build checks
echo -e "${YELLOW}8. Docker Build${NC}"
if docker build -q backend -t collab-crdt-backend:test 2>/dev/null; then
    echo -e "${GREEN}✓${NC} Backend builds successfully"
    ((PASS++))
    docker rmi collab-crdt-backend:test > /dev/null 2>&1
else
    echo -e "${RED}✗${NC} Backend build failed"
    ((FAIL++))
fi

if docker build -q frontend -t collab-crdt-frontend:test 2>/dev/null; then
    echo -e "${GREEN}✓${NC} Frontend builds successfully"
    ((PASS++))
    docker rmi collab-crdt-frontend:test > /dev/null 2>&1
else
    echo -e "${RED}✗${NC} Frontend build failed"
    ((FAIL++))
fi
echo ""

# 9. Environment variables
echo -e "${YELLOW}9. Environment Variables${NC}"
required_vars=("APP_VERSION" "DEBUG" "ALLOWED_ORIGINS" "MAX_ROOMS")
for var in "${required_vars[@]}"; do
    if grep -q "^${var}=" .env.production; then
        echo -e "${GREEN}✓${NC} $var defined"
        ((PASS++))
    else
        echo -e "${RED}✗${NC} $var missing from .env.production"
        ((FAIL++))
    fi
done
echo ""

# Summary
echo "=================================="
echo -e "${BLUE}Summary${NC}"
echo -e "${GREEN}Passed: $PASS${NC}"
echo -e "${RED}Failed: $FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed. Ready to deploy!${NC}"
    exit 0
else
    echo -e "${RED}✗ Fix the $FAIL issue(s) before deploying.${NC}"
    exit 1
fi
