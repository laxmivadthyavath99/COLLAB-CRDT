@echo off
REM deploy-aws.bat - Deploy to AWS ECS on Windows

setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo.
echo Deploy to AWS ECS
echo =================
echo.

REM Check AWS CLI
where aws >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] AWS CLI not installed
    echo Install with: pip install awscli
    echo   or: choco install awscli
    exit /b 1
)

REM Check credentials
aws sts get-caller-identity >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] AWS credentials not configured
    echo Run: aws configure
    exit /b 1
)

REM Get inputs
set REGION=us-east-1
set STACK_NAME=collab-crdt-prod
set ENVIRONMENT=prod

echo First, push Docker images to ECR:
echo.

REM Get account ID
for /f %%i in ('aws sts get-caller-identity --query Account --output text') do set ACCOUNT_ID=%%i
echo AWS Account ID: !ACCOUNT_ID!

REM Create ECR repos
echo [1/4] Creating ECR repository...
aws ecr create-repository ^
  --repository-name collab-crdt/backend ^
  --region !REGION! >nul 2>&1

aws ecr create-repository ^
  --repository-name collab-crdt/frontend ^
  --region !REGION! >nul 2>&1

echo   (repos ready or already exist)

REM Login to ECR
echo [2/4] Logging in to ECR...
for /f %%i in ('aws ecr get-login-password --region !REGION!') do (
    docker login --username AWS --password %%i !ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com
)

REM Build and push backend
echo [3/4] Building and pushing backend...
docker build -t collab-crdt-backend:latest ./backend
docker tag collab-crdt-backend:latest !ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/backend:latest
docker push !ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/backend:latest

set BACKEND_IMAGE=!ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/backend:latest
echo [OK] Backend pushed: !BACKEND_IMAGE!

REM Build and push frontend
echo [4/4] Building and pushing frontend...
docker build -t collab-crdt-frontend:latest ./frontend
docker tag collab-crdt-frontend:latest !ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/frontend:latest
docker push !ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/frontend:latest

set FRONTEND_IMAGE=!ACCOUNT_ID!.dkr.ecr.!REGION!.amazonaws.com/collab-crdt/frontend:latest
echo [OK] Frontend pushed: !FRONTEND_IMAGE!

echo.
echo [5/5] Creating CloudFormation stack...

aws cloudformation create-stack ^
  --stack-name !STACK_NAME! ^
  --template-body file://.aws/cloudformation.yaml ^
  --region !REGION! ^
  --parameters ^
    ParameterKey=Environment,ParameterValue=!ENVIRONMENT! ^
    ParameterKey=BackendImageUri,ParameterValue=!BACKEND_IMAGE! ^
    ParameterKey=FrontendImageUri,ParameterValue=!FRONTEND_IMAGE! ^
  --capabilities CAPABILITY_IAM 2>nul

if %errorlevel% neq 0 (
    echo Updating existing stack...
    aws cloudformation update-stack ^
      --stack-name !STACK_NAME! ^
      --template-body file://.aws/cloudformation.yaml ^
      --region !REGION! ^
      --parameters ^
        ParameterKey=Environment,ParameterValue=!ENVIRONMENT! ^
        ParameterKey=BackendImageUri,ParameterValue=!BACKEND_IMAGE! ^
        ParameterKey=FrontendImageUri,ParameterValue=!FRONTEND_IMAGE! ^
      --capabilities CAPABILITY_IAM
)

echo [OK] CloudFormation stack deployed

echo.
echo Waiting for stack creation (5-10 minutes)...
timeout /t 10 /nobreak

echo.
echo [SUCCESS] Deployment complete!
echo.
echo View in AWS Console:
echo   https://console.aws.amazon.com/ecs/v2/clusters
echo.
echo View logs:
echo   aws logs tail /ecs/collab-crdt-backend-!ENVIRONMENT! --follow
echo   aws logs tail /ecs/collab-crdt-frontend-!ENVIRONMENT! --follow
echo.
