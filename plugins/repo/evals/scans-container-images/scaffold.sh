#!/usr/bin/env bash
# Writes a small Node API with a Dockerfile and no CI, so the plan covers image publishing.
set -euo pipefail

cat > 'package.json' <<'FIXTURE'
{
  "name": "orders-api",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "start": "node server.js"
  }
}
FIXTURE

cat > 'server.js' <<'FIXTURE'
import { createServer } from "node:http";

createServer((request, response) => {
  response.writeHead(200, { "content-type": "application/json" });
  response.end(JSON.stringify({ status: "ok" }));
}).listen(8080);
FIXTURE

cat > 'Dockerfile' <<'FIXTURE'
FROM node:24-alpine
WORKDIR /app
COPY package.json server.js ./
EXPOSE 8080
CMD ["node", "server.js"]
FIXTURE
