#!/bin/bash
# test-local.sh - Integration test with docker-compose

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🧪 Local Integration Test${NC}"
echo "========================"
echo ""

# Start services
echo -e "${YELLOW}Starting services...${NC}"
docker-compose up -d

# Wait for services
echo -e "${YELLOW}Waiting for services to be ready...${NC}"
sleep 10

# Helper function for HTTP requests
http_test() {
    local method=$1
    local url=$2
    local name=$3
    local expected_status=$4
    
    status=$(curl -s -o /dev/null -w "%{http_code}" -X $method $url 2>/dev/null || echo "000")
    
    if [ "$status" = "$expected_status" ]; then
        echo -e "${GREEN}✓${NC} $name (HTTP $status)"
        return 0
    else
        echo -e "${RED}✗${NC} $name (expected $expected_status, got $status)"
        return 1
    fi
}

FAIL=0

# Test backend
echo -e "${YELLOW}Backend Tests${NC}"
http_test "GET" "http://localhost:8000/api/health" "Health check" "200" || ((FAIL++))

# Create room
echo -e "${YELLOW}Room Management Tests${NC}"
ROOM_ID="test-room-$(date +%s)"
create_response=$(curl -s -X POST http://localhost:8000/api/rooms \
  -H "Content-Type: application/json" \
  -d "{\"room_id\": \"$ROOM_ID\", \"document_name\": \"test.py\"}")

if echo "$create_response" | grep -q "$ROOM_ID"; then
    echo -e "${GREEN}✓${NC} Create room"
else
    echo -e "${RED}✗${NC} Create room"
    ((FAIL++))
fi

# Get room
http_test "GET" "http://localhost:8000/api/rooms/$ROOM_ID" "Get room details" "200" || ((FAIL++))

# List rooms
http_test "GET" "http://localhost:8000/api/rooms" "List rooms" "200" || ((FAIL++))

# Conflict detection
echo -e "${YELLOW}Conflict Detection Tests${NC}"
analysis_response=$(curl -s -X POST http://localhost:8000/api/analysis/ \
  -H "Content-Type: application/json" \
  -d '{"source": "def foo():\n    pass\ndef foo():\n    return 1\n"}')

if echo "$analysis_response" | grep -q "DUPLICATE_DEF"; then
    echo -e "${GREEN}✓${NC} Detect duplicate definition"
else
    echo -e "${RED}✗${NC} Detect duplicate definition"
    ((FAIL++))
fi

# Frontend
echo -e "${YELLOW}Frontend Tests${NC}"
http_test "GET" "http://localhost" "Frontend loads" "200" || ((FAIL++))

# Swagger docs
echo -e "${YELLOW}Documentation Tests${NC}"
http_test "GET" "http://localhost:8000/docs" "Swagger UI" "200" || ((FAIL++))

# Stop services
echo ""
echo -e "${YELLOW}Cleaning up...${NC}"
docker-compose down

echo ""
echo "================================"
if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    echo ""
    echo "Ready to deploy:"
    echo "  ./scripts/build-docker.sh"
    echo "  ./scripts/deploy-render.sh  # or deploy-aws.sh"
    exit 0
else
    echo -e "${RED}✗ $FAIL test(s) failed${NC}"
    exit 1
fi
