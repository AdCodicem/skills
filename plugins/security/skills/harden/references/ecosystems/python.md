# Python module (partial)

**State: partial.** Detection, a few Django findings and a control map
exist; the per-framework code, verification commands and pitfalls are not
written yet. Apply the core areas, use this map as a starting point, and cite
each control from the framework's own documentation in the plan.

## Detection

`detect.py` reports under `ecosystems.python`: the `pyproject.toml` and
`requirements*.txt` files, the frameworks found (`django`, `flask`,
`fastapi`, `starlette`, `litestar`, `aiohttp`), the security-relevant
packages, and, for Django settings files, the `secure-hsts-seconds`,
`session-cookie-secure` and `csrf-cookie-secure` signals and the
`django-debug-true` and `django-allowed-hosts-any` findings.

## Controls by area

| Area | Django | Flask | FastAPI |
| --- | --- | --- | --- |
| Authentication | `mozilla-django-oidc` or `authlib` for OpenID Connect | `authlib` | `authlib` or `pyjwt` (`jwt.decode` with `audience`, `issuer`, `algorithms`) in a dependency |
| Authorization | `LoginRequiredMiddleware` (Django 5.1) to deny by default; object checks in querysets | A `before_request` hook that denies by default | A global dependency on the router or app; object checks in queries |
| Input | Forms and serializers (Django REST framework) | `pydantic` or `marshmallow` | `pydantic` models with `extra="forbid"` |
| Headers | `SecurityMiddleware` settings (`SECURE_HSTS_SECONDS`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_REFERRER_POLICY`), `django-csp` | `flask-talisman` | A middleware that sets the headers |
| CORS | `django-cors-headers` with `CORS_ALLOWED_ORIGINS` | `flask-cors` with explicit origins | `CORSMiddleware` with explicit origins |
| CSRF | `CsrfViewMiddleware` on, `CSRF_COOKIE_SECURE` | `flask-wtf` CSRF | Same-site cookies and a token for cookie sessions |
| Sessions | `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE` | `SESSION_COOKIE_*` settings | — |
| Rate limiting | `django-ratelimit` or the gateway | `flask-limiter` | `slowapi` or the gateway |
| Passwords | Argon2 first in `PASSWORD_HASHERS` (`argon2-cffi`) | `argon2-cffi` | `argon2-cffi` |
| Proxy | `SECURE_PROXY_SSL_HEADER` and `USE_X_FORWARDED_HOST` only behind a proxy that sets them | `ProxyFix` with the exact hop counts | `--forwarded-allow-ips` on the ASGI server, set to the proxy |
| Production | `DEBUG = False`, explicit `ALLOWED_HOSTS` | `debug=False` | No `--reload`, docs endpoints protected or off |

## Verify (to complete)

- Django: `python manage.py check --deploy`.
- `pip-audit` or the package manager's audit: owned by `/repo:init`, verify
  only.
- The header, CORS and authentication checks of the core areas, with `curl`
  against a local run.

## Missing

- Findings for Flask and FastAPI (`debug=True`, `allow_origins=["*"]`, JWT
  decode without audience) in `detect.py`.
- Framework-specific code for each fix, verification tests, pitfalls.
