#!/bin/bash
# deploy-aws.sh - Deploy to AWS ECS via CloudFormation

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🚀 Deploy to AWS ECS${NC}"
echo "===================="
echo ""

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}✗ AWS CLI not installed${NC}"
    echo "Install with: pip install awscli"
    exit 1
fi

# Check credentials
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo -e "${RED}✗ AWS credentials not configured${NC}"
    echo "Set up with: aws configure"
    exit 1
fi

# Get inputs
read -p "AWS Region (default: us-east-1): " REGION
REGION=${REGION:-us-east-1}

read -p "Stack name (default: collab-crdt-prod): " STACK_NAME
STACK_NAME=${STACK_NAME:-collab-crdt-prod}

read -p "Environment (dev/staging/prod): " ENVIRONMENT
ENVIRONMENT=${ENVIRONMENT:-prod}

echo ""
echo "First, push Docker images to ECR:"
echo ""

# Get account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${YELLOW}AWS Account ID:${NC} $ACCOUNT_ID"

# Create ECR repo if needed
echo -e "${YELLOW}Creating ECR repository...${NC}"
aws ecr create-repository \
  --repository-name collab-crdt/backend \
  --region $REGION \
  2>/dev/null || echo "  (repo already exists)"

aws ecr create-repository \
  --repository-name collab-crdt/frontend \
  --region $REGION \
  2>/dev/null || echo "  (repo already exists)"

# Login to ECR
echo -e "${YELLOW}Logging in to ECR...${NC}"
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

# Build and push backend
echo -e "${YELLOW}Building and pushing backend...${NC}"
docker build -t collab-crdt-backend:latest ./backend
docker tag collab-crdt-backend:latest $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest

BACKEND_IMAGE="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/backend:latest"
echo -e "${GREEN}✓ Backend pushed:${NC} $BACKEND_IMAGE"

# Build and push frontend
echo -e "${YELLOW}Building and pushing frontend...${NC}"
docker build -t collab-crdt-frontend:latest ./frontend
docker tag collab-crdt-frontend:latest $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/frontend:latest
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/frontend:latest

FRONTEND_IMAGE="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/collab-crdt/frontend:latest"
echo -e "${GREEN}✓ Frontend pushed:${NC} $FRONTEND_IMAGE"

echo ""
echo -e "${YELLOW}Creating CloudFormation stack...${NC}"

# Deploy CloudFormation stack
aws cloudformation create-stack \
  --stack-name $STACK_NAME \
  --template-body file://.aws/cloudformation.yaml \
  --region $REGION \
  --parameters \
    ParameterKey=Environment,ParameterValue=$ENVIRONMENT \
    ParameterKey=BackendImageUri,ParameterValue=$BACKEND_IMAGE \
    ParameterKey=FrontendImageUri,ParameterValue=$FRONTEND_IMAGE \
  --capabilities CAPABILITY_IAM 2>/dev/null || \
  
# Update if exists
aws cloudformation update-stack \
  --stack-name $STACK_NAME \
  --template-body file://.aws/cloudformation.yaml \
  --region $REGION \
  --parameters \
    ParameterKey=Environment,ParameterValue=$ENVIRONMENT \
    ParameterKey=BackendImageUri,ParameterValue=$BACKEND_IMAGE \
    ParameterKey=FrontendImageUri,ParameterValue=$FRONTEND_IMAGE \
  --capabilities CAPABILITY_IAM 2>/dev/null || true

echo -e "${GREEN}✓ CloudFormation stack deployed${NC}"

echo ""
echo -e "${YELLOW}Waiting for stack creation (this may take 5-10 minutes)...${NC}"

# Wait for stack
aws cloudformation wait stack-create-complete \
  --stack-name $STACK_NAME \
  --region $REGION 2>/dev/null || \
aws cloudformation wait stack-update-complete \
  --stack-name $STACK_NAME \
  --region $REGION 2>/dev/null || true

echo -e "${GREEN}✓ Stack creation complete${NC}"

echo ""
echo -e "${YELLOW}Getting outputs...${NC}"

# Get outputs
ALB_DNS=$(aws cloudformation describe-stacks \
  --stack-name $STACK_NAME \
  --region $REGION \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerDNS`].OutputValue' \
  --output text)

echo ""
echo -e "${GREEN}✓ Deployment complete!${NC}"
echo ""
echo "Access your app:"
echo -e "  ${BLUE}http://$ALB_DNS${NC}"
echo ""
echo "View in AWS Console:"
echo -e "  ${BLUE}https://console.aws.amazon.com/ecs/v2/clusters${NC}"
echo ""
echo "View logs:"
echo "  aws logs tail /ecs/collab-crdt-backend-$ENVIRONMENT --follow"
echo "  aws logs tail /ecs/collab-crdt-frontend-$ENVIRONMENT --follow"
