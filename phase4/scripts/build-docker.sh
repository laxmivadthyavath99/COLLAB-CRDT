#!/bin/bash
# build-docker.sh - Build and test Docker images locally

set -e

echo "🐳 Building Docker images..."

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Backend
echo -e "${YELLOW}[1/4]${NC} Building backend..."
docker build -t collab-crdt-backend:latest ./backend
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Backend built${NC}"
else
    echo -e "${RED}✗ Backend build failed${NC}"
    exit 1
fi

# Frontend
echo -e "${YELLOW}[2/4]${NC} Building frontend..."
docker build -t collab-crdt-frontend:latest ./frontend
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Frontend built${NC}"
else
    echo -e "${RED}✗ Frontend build failed${NC}"
    exit 1
fi

# Test compose file syntax
echo -e "${YELLOW}[3/4]${NC} Validating docker-compose..."
docker-compose config > /dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ docker-compose.yml valid${NC}"
else
    echo -e "${RED}✗ docker-compose.yml invalid${NC}"
    exit 1
fi

docker-compose -f docker-compose.prod.yml config > /dev/null
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ docker-compose.prod.yml valid${NC}"
else
    echo -e "${RED}✗ docker-compose.prod.yml invalid${NC}"
    exit 1
fi

# Image info
echo -e "${YELLOW}[4/4]${NC} Image information:"
echo ""
docker images | grep collab-crdt

echo ""
echo -e "${GREEN}✓ All Docker builds successful!${NC}"
echo ""
echo "Next steps:"
echo "  docker-compose up              # Run locally (dev)"
echo "  docker-compose -f docker-compose.prod.yml up  # Run locally (prod)"
echo "  docker push <registry>/backend:latest          # Push to registry"
echo "  docker push <registry>/frontend:latest         # Push to registry"
