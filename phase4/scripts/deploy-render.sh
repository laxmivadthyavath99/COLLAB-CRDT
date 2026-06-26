#!/bin/bash
# deploy-render.sh - Deploy to Render

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🚀 Deploy to Render${NC}"
echo "===================="
echo ""

# Check if render CLI is installed
if ! command -v render &> /dev/null; then
    echo -e "${YELLOW}⚠ render CLI not installed${NC}"
    echo "Install with: npm install -g render"
    echo ""
    echo "Manual steps:"
    echo "1. Go to https://dashboard.render.com"
    echo "2. Click 'New' → 'Web Service'"
    echo "3. Connect GitHub repo"
    echo "4. Render auto-detects render.yaml"
    echo "5. Click 'Deploy'"
    exit 0
fi

# Get Render API key
if [ -z "$RENDER_API_KEY" ]; then
    echo -e "${RED}✗ RENDER_API_KEY environment variable not set${NC}"
    echo "Set with: export RENDER_API_KEY=your_api_key"
    echo "Get API key from: https://dashboard.render.com/account"
    exit 1
fi

# Get service IDs
echo "Enter your Render service IDs (find in https://dashboard.render.com):"
read -p "Backend service ID (srv-...): " BACKEND_ID
read -p "Frontend service ID (srv-...): " FRONTEND_ID

if [ -z "$BACKEND_ID" ] || [ -z "$FRONTEND_ID" ]; then
    echo -e "${RED}✗ Service IDs required${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}Deploying...${NC}"

# Trigger backend deployment
echo "Deploying backend..."
curl --request POST \
  --url "https://api.render.com/deploy/srv-${BACKEND_ID}?key=${RENDER_API_KEY}" \
  --header 'Content-Type: application/json'

echo ""

# Trigger frontend deployment
echo "Deploying frontend..."
curl --request POST \
  --url "https://api.render.com/deploy/srv-${FRONTEND_ID}?key=${RENDER_API_KEY}" \
  --header 'Content-Type: application/json'

echo ""
echo -e "${YELLOW}Waiting for deployment (30s)...${NC}"
sleep 30

# Health check
echo -e "${YELLOW}Health check...${NC}"
if curl -f https://collab-crdt-api.onrender.com/api/health 2>/dev/null; then
    echo -e "${GREEN}✓ Backend healthy${NC}"
else
    echo -e "${RED}✗ Backend health check failed${NC}"
fi

if curl -f https://collab-crdt.onrender.com/ 2>/dev/null; then
    echo -e "${GREEN}✓ Frontend healthy${NC}"
else
    echo -e "${RED}✗ Frontend health check failed${NC}"
fi

echo ""
echo -e "${GREEN}✓ Deployment triggered!${NC}"
echo ""
echo "View deployment status:"
echo "  https://dashboard.render.com/services"
echo ""
echo "Access your app:"
echo "  Frontend: https://collab-crdt.onrender.com"
echo "  Backend API: https://collab-crdt-api.onrender.com/docs"
