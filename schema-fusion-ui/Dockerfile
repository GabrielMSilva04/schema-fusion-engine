# Multi-stage Dockerfile for SchemaFusion UI
# Supports both development (watch mode) and production builds
# Usage:
#   Development: docker build --build-arg MODE=dev -t schema-fusion-ui:dev .
#   Production:  docker build --build-arg MODE=prod -t schema-fusion-ui:prod .

ARG MODE=prod

# Development stage
FROM node:20-alpine AS dev
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Expose port (configurable via UI_INTERNAL_PORT env var, defaults to 5173)
# Note: EXPOSE doesn't support variables, but we expose common ports
EXPOSE 5173

# Start Vite dev server with host binding for Docker on port 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

# Production build stage
FROM node:20-alpine AS builder
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Allow Vite env vars (e.g., VITE_API_URL) to be passed at build time
ARG VITE_API_URL
ENV VITE_API_URL=${VITE_API_URL}

# Build the application
RUN npm run build

# Production stage
FROM nginx:alpine AS prod
WORKDIR /app

# Copy built files from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 5173 (same as dev mode for consistency)
EXPOSE 5173

# Start nginx
CMD ["nginx", "-g", "daemon off;"]

# Final stage - select based on MODE
FROM ${MODE} AS final
