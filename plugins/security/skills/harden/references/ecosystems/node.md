# Node.js module (partial)

**State: partial.** Detection and a control map for the common frameworks
exist; the per-framework code, verification commands and pitfalls are not
written yet. Apply the core areas, use this map as a starting point, and
cite each control from the framework's own documentation in the plan.

## Detection

`detect.py` reports under `ecosystems.node`: the `package.json` files, the
frameworks found (`express`, `fastify`, `koa`, `hono`, `@nestjs/core`,
`next`, `nuxt`, `@remix-run/node`, `@sveltejs/kit`) and the security-relevant
packages already present (`helmet`, `cors`, rate limiters, CSRF, JWT and
OpenID Connect clients, validation, logging libraries). It has no `signals`
or code findings yet: read the entry point and middleware setup.

## Controls by area

| Area | Express / Fastify / NestJS | Next.js |
| --- | --- | --- |
| Authentication | `openid-client` or `passport` with an OpenID Connect strategy; `jose` (`jwtVerify` with `issuer`, `audience`, `algorithms`) for bearer tokens | The framework's middleware with an OpenID Connect library; tokens kept server-side |
| Authorization | A global guard or middleware that denies by default (NestJS: a global `APP_GUARD`), object-level checks in the data layer | Checks in server actions and route handlers, not only in middleware |
| Input | A schema validator on every route (`zod`, `ajv` through Fastify schemas, `class-validator` with `whitelist` and `forbidNonWhitelisted` in NestJS) | `zod` in server actions and route handlers |
| Headers | `helmet` / `@fastify/helmet` | `headers()` in `next.config` with a nonce-based CSP |
| CORS | `cors` / `@fastify/cors` with an explicit origin list | Route handler headers |
| CSRF | Same-site cookies plus a CSRF token (`csrf-csrf`) for cookie sessions; `csurf` is deprecated | Server actions check the `Origin` header; keep it on |
| Rate limiting | `express-rate-limit` / `@fastify/rate-limit` with a shared store for several instances | At the platform or gateway |
| Logging | `pino` with `redact` paths for secrets and personal data | Same |
| Secrets | The cloud SDK's secret client or platform injection; no `.env` in images | Same |
| Containers | Distroless or `-slim` Node images run as the `node` user; `npm ci --omit=dev` in a build stage | Standalone output in a minimal image |
| Proxy | `app.set('trust proxy', <proxy subnet or hop count>)`, never `true` | Platform setting |

## Verify (to complete)

- `npm audit --omit=dev` (or the package manager's equivalent): owned by
  `/repo:init`, verify only.
- The header, CORS and authentication checks of the core areas, with `curl`
  against a local run.

## Missing

- `signals` and findings in `detect.py` (helmet use, `trust proxy`, JWT
  verification options, `cors({ origin: '*' })`).
- Framework-specific code for each fix, verification tests, pitfalls.
