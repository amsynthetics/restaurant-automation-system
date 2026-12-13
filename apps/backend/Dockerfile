# Phase 0 backend image. Build context: repo root
#   docker build -f apps/backend/Dockerfile .
# Multi-stage, non-root runtime user. No secrets baked in.
FROM node:22-alpine AS build
WORKDIR /repo
RUN corepack enable
COPY package.json pnpm-workspace.yaml ./
COPY apps/backend/package.json apps/backend/package.json
COPY packages/contracts/package.json packages/contracts/package.json
RUN pnpm install --no-frozen-lockfile --filter @am/backend...
COPY apps/backend apps/backend
RUN pnpm --filter @am/backend run build

FROM node:22-alpine AS runtime
ENV NODE_ENV=production
WORKDIR /app
RUN addgroup -S app && adduser -S app -G app
COPY --from=build /repo/apps/backend/dist ./dist
COPY --from=build /repo/apps/backend/package.json ./package.json
USER app
EXPOSE 3000
CMD ["node", "dist/main.js"]
