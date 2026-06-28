# syntax=docker/dockerfile:1
# Frontend Dockerfile — Enterprise AI Assistant
# Multi-stage build: build the React/Vite app with Node, then serve the static
# bundle with nginx (SPA routing + /api reverse proxy).

# ===========================================================================
# Stage 1: builder — compile the production bundle
# ===========================================================================
FROM node:20-alpine AS builder

WORKDIR /app

# Copy lockfile first for a deterministic, cacheable dependency install.
COPY package.json package-lock.json ./
RUN npm ci

# Copy the rest of the source.
COPY . .

# Bake a RELATIVE API base URL into the bundle so that, in production, the
# browser sends API requests to the same origin (nginx), which then reverse-
# proxies them to the backend. This overrides the hardcoded localhost:8000
# default used for local (non-Docker) development.
ENV VITE_API_URL=/api/v1

RUN npm run build

# ===========================================================================
# Stage 2: runtime — nginx serves the SPA
# ===========================================================================
FROM nginx:alpine

# Remove default static assets and site config shipped with the nginx image.
RUN rm -rf /usr/share/nginx/html/* /etc/nginx/conf.d/default.conf

# Copy the built static assets from the builder stage.
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy the shared nginx configuration (SPA routing + /api proxy).
#
# The file lives in the repository's docker/ directory, which is OUTSIDE the
# frontend build context. It is exposed to this build as a NAMED build context
# called "root" via:
#   - docker-compose.yml   -> build.additional_contexts: { root: "../" }
#   - CI (deploy.yml)       -> build-contexts: root=.
# For a standalone `docker build`, pass: --build-context root=<repo-root>
COPY --from=root docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

# Liveness probe for the nginx web server.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q --spider http://127.0.0.1/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
