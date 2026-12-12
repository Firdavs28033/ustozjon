# Development image for the Nuxt apps (frontend and studio). Run `pnpm dev` on the host for hot reload.
FROM node:22-alpine
RUN corepack enable
WORKDIR /repo
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY packages ./packages
COPY frontend/package.json ./frontend/package.json
COPY studio/package.json ./studio/package.json
RUN pnpm install --frozen-lockfile --ignore-scripts
COPY frontend ./frontend
COPY studio ./studio
ARG APP=frontend
# The /api proxy target is fixed at build time (Nitro route rule).
ARG NUXT_API_ORIGIN=http://backend:8000
ENV NUXT_API_ORIGIN=${NUXT_API_ORIGIN}
ENV APP=${APP}
RUN pnpm --filter "./${APP}" exec nuxt prepare && pnpm --filter "./${APP}" build
USER node
CMD ["sh", "-c", "node /repo/${APP}/.output/server/index.mjs"]
