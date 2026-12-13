FROM node:26-bookworm-slim
WORKDIR /app
COPY . .
RUN npm ci --no-audit --no-fund \
    && mkdir -p /app/.quartz-cache /app/quartz/.quartz-cache
ENTRYPOINT ["node", "/app/quartz/bootstrap-cli.mjs"]
