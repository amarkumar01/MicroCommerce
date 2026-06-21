# Batch 1: Containerization And ECR

This batch creates Docker images for every application component and pushes them to AWS ECR. AWS is only used as the image registry in this batch.

## 1. Confirm Required Tools

```bash
docker --version
aws --version
```

Why: Docker builds and runs images. AWS CLI creates ECR repositories and authenticates Docker to push images.

## 2. Configure AWS Variables

Use your preferred AWS region:

```bash
export AWS_REGION=eu-west-2
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
export IMAGE_TAG=0.1.0
```

Why: These variables avoid repeating account, region and tag values in every command.

## 3. Validate AWS Identity

```bash
aws sts get-caller-identity
```

Why: This confirms the AWS CLI is authenticated to the account where ECR repositories will be created.

## 4. Create ECR Repositories

```bash
for image in \
  gateway \
  auth-service \
  user-service \
  product-service \
  category-service \
  inventory-service \
  search-service \
  cart-service \
  order-service \
  payment-service \
  shipping-service \
  review-service \
  recommendation-service \
  notification-service \
  seller-service \
  analytics-service \
  customer-app \
  admin-seller-app
do
  aws ecr create-repository \
    --region "$AWS_REGION" \
    --repository-name "microcommerce/${image}" \
    || true
done
```

Why: ECR repositories store Docker images so EKS worker nodes can pull them later.

## 5. Authenticate Docker To ECR

```bash
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "$ECR_REGISTRY"
```

Why: Docker needs a temporary ECR credential before it can push images.

## 6. Build And Test Gateway Image Locally

```bash
docker build -f Dockerfile.backend \
  --build-arg SERVICE_PATH=gateway \
  -t microcommerce/gateway:local .
```

Run it:

```bash
docker run --rm \
  -e PORT=8000 \
  -p 8000:8000 \
  microcommerce/gateway:local
```

In another terminal:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/products
```

Why: This proves the backend container starts correctly before pushing it to a registry.

## 7. Build Backend Images

```bash
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=gateway -t "$ECR_REGISTRY/microcommerce/gateway:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/auth-service -t "$ECR_REGISTRY/microcommerce/auth-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/user-service -t "$ECR_REGISTRY/microcommerce/user-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/product-service -t "$ECR_REGISTRY/microcommerce/product-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/category-service -t "$ECR_REGISTRY/microcommerce/category-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/inventory-service -t "$ECR_REGISTRY/microcommerce/inventory-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/search-service -t "$ECR_REGISTRY/microcommerce/search-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/cart-service -t "$ECR_REGISTRY/microcommerce/cart-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/order-service -t "$ECR_REGISTRY/microcommerce/order-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/payment-service -t "$ECR_REGISTRY/microcommerce/payment-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/shipping-service -t "$ECR_REGISTRY/microcommerce/shipping-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/review-service -t "$ECR_REGISTRY/microcommerce/review-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/recommendation-service -t "$ECR_REGISTRY/microcommerce/recommendation-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/notification-service -t "$ECR_REGISTRY/microcommerce/notification-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/seller-service -t "$ECR_REGISTRY/microcommerce/seller-service:$IMAGE_TAG" .
docker build -f Dockerfile.backend --build-arg SERVICE_PATH=services/analytics-service -t "$ECR_REGISTRY/microcommerce/analytics-service:$IMAGE_TAG" .
```

Why: Each backend service gets a separately versioned image even though they share one reusable Dockerfile.

## 8. Build And Test Customer Frontend Image Locally

For local browser testing, point the UI at your local gateway:

```bash
docker build -f Dockerfile.frontend \
  --build-arg APP_PATH=frontend/customer-app \
  --build-arg VITE_API_BASE_URL=http://127.0.0.1:8000 \
  -t microcommerce/customer-app:local .
```

Run it:

```bash
docker run --rm -p 3000:80 microcommerce/customer-app:local
```

Open:

```text
http://127.0.0.1:3000
```

Why: This proves the frontend container serves the built Vite app through Nginx.

## 9. Build Frontend Images For ECR

Use placeholder API hostnames now; we will create matching Ingress rules in Batch 4.

```bash
docker build -f Dockerfile.frontend \
  --build-arg APP_PATH=frontend/customer-app \
  --build-arg VITE_API_BASE_URL=http://api.microcommerce.local \
  -t "$ECR_REGISTRY/microcommerce/customer-app:$IMAGE_TAG" .

docker build -f Dockerfile.frontend \
  --build-arg APP_PATH=frontend/admin-seller-app \
  --build-arg VITE_API_BASE_URL=http://api.microcommerce.local \
  -t "$ECR_REGISTRY/microcommerce/admin-seller-app:$IMAGE_TAG" .
```

Why: Vite injects API configuration at build time. The frontend image must be rebuilt if this public API URL changes.

## 10. Push All Images To ECR

```bash
for image in \
  gateway \
  auth-service \
  user-service \
  product-service \
  category-service \
  inventory-service \
  search-service \
  cart-service \
  order-service \
  payment-service \
  shipping-service \
  review-service \
  recommendation-service \
  notification-service \
  seller-service \
  analytics-service \
  customer-app \
  admin-seller-app
do
  docker push "$ECR_REGISTRY/microcommerce/${image}:$IMAGE_TAG"
done
```

Why: Once images are pushed, Kubernetes Deployments can reference immutable image tags from ECR.

## 11. Confirm Images Exist In ECR

```bash
aws ecr list-images \
  --region "$AWS_REGION" \
  --repository-name microcommerce/gateway
```

```bash
aws ecr describe-images \
  --region "$AWS_REGION" \
  --repository-name microcommerce/customer-app
```

Why: This verifies the push completed and the images are available for EKS to pull in Batch 4.

## Batch 1 Completion Criteria

- Backend Dockerfile exists.
- Frontend Dockerfile exists.
- `.dockerignore` exists.
- Gateway container runs locally and `/health` works.
- Customer frontend container runs locally.
- All 18 images are pushed to ECR with tag `0.1.0`.
