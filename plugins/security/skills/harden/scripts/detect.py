"""Describe an application's security posture for the harden skill: what it is
made of, what protects it, and what looks wrong.

Prints JSON with:

- `ecosystems`: the ecosystems found (dotnet with a full module; node and
  python with a partial one; go, java, rust, php, ruby without one), with the
  frameworks, web projects and security-relevant packages of each, and the
  security controls whose code or configuration was found (`signals`:
  authentication schemes, fallback policy, forwarded headers, HSTS, CORS,
  antiforgery, rate limiting, Data Protection, redaction, analyzers...);
- `containers`: Dockerfiles (base images, digest pinning, effective final
  user, chiseled or distroless base), compose files, Kubernetes workloads and
  the hardening fields they set or miss, NetworkPolicy, Helm charts;
- `iac`: infrastructure-as-code files by tool;
- `exposure_hints`: what suggests the application is reachable from the
  internet (ingress, load balancers, external ingress, public IPs);
- `secrets`: likely secrets in configuration and source files, as kind, file,
  line and key; **values are never printed**;
- `findings`: risky patterns, each with a rule id, the area of the skill it
  belongs to, the file and line (for example `jwt-audience-not-validated`);
- `repo_init`: the repository-level items `/repo:init` owns (security policy,
  code scanning, Scorecard, dependency updates, action pinning, image
  scanning), reported for verification only.

Detection is heuristic (regular expressions over text, no build): every
finding is a lead to confirm by reading the file, not a verdict.

Standard library only. Reads files under --root, never writes anything, never
runs a command and never touches the network.

Usage:
    python3 scripts/detect.py [--root DIR]

Exit codes: 0 on success, 2 when --root is not a directory.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIPPED_DIRS = {
    ".git",
    "node_modules",
    "bin",
    "obj",
    ".venv",
    "venv",
    "dist",
    "build",
    ".tox",
    "__pycache__",
    ".terraform",
    "vendor",
    "target",
}
MAX_FILES = 20_000
MAX_FILE_BYTES = 1_000_000

# --------------------------------------------------------------------------
# Ecosystems

OTHER_ECOSYSTEMS = {
    "go": ("go.mod",),
    "java": ("pom.xml", "build.gradle", "build.gradle.kts"),
    "rust": ("Cargo.toml",),
    "php": ("composer.json",),
    "ruby": ("Gemfile",),
}

NODE_FRAMEWORKS = {
    "express",
    "fastify",
    "koa",
    "hono",
    "@nestjs/core",
    "next",
    "nuxt",
    "@remix-run/node",
    "@sveltejs/kit",
}
NODE_SECURITY_PACKAGES = {
    "helmet",
    "@fastify/helmet",
    "cors",
    "@fastify/cors",
    "express-rate-limit",
    "@fastify/rate-limit",
    "csrf-csrf",
    "csurf",
    "jsonwebtoken",
    "jose",
    "passport",
    "openid-client",
    "zod",
    "joi",
    "express-validator",
    "pino",
    "winston",
}
PYTHON_FRAMEWORKS = {"django", "flask", "fastapi", "starlette", "litestar", "aiohttp"}
PYTHON_SECURITY_PACKAGES = {
    "django-csp",
    "django-cors-headers",
    "flask-talisman",
    "flask-cors",
    "flask-limiter",
    "slowapi",
    "pyjwt",
    "python-jose",
    "authlib",
    "argon2-cffi",
    "bcrypt",
    "cryptography",
    "pydantic",
}

# .NET signals: name -> pattern over C# source.
DOTNET_CODE_SIGNALS: dict[str, str] = {
    "jwt-bearer": r"\.AddJwtBearer\s*\(",
    "openid-connect": r"\.AddOpenIdConnect\s*\(",
    "cookie-auth": r"\.AddCookie\s*\(",
    "identity": r"\.Add(?:Default)?Identity(?:Core|ApiEndpoints)?\s*<",
    "passkeys": r"IdentityPasskeyOptions|PasskeySignInAsync",
    "fallback-policy": r"FallbackPolicy\s*=|SetFallbackPolicy\s*\(",
    "authorization-policies": r"\.AddPolicy\s*\(|AddAuthorizationBuilder\s*\(",
    "allow-anonymous": r"AllowAnonymous",
    "forwarded-headers": r"UseForwardedHeaders\s*\(|ForwardedHeadersOptions",
    "hsts": r"\.UseHsts\s*\(",
    "https-redirection": r"\.UseHttpsRedirection\s*\(",
    "cors": r"\.AddCors\s*\(",
    "antiforgery": r"\.(?:Add|Use)Antiforgery\s*\(",
    "rate-limiting": r"\.AddRateLimiter\s*\(|\.UseRateLimiter\s*\(",
    "data-protection": r"\.AddDataProtection\s*\(",
    "data-protection-persisted": r"\.PersistKeysTo\w+\s*\(",
    "data-protection-key-encryption": r"\.ProtectKeysWith\w+\s*\(",
    "security-headers": r"\.UseSecurityHeaders\s*\(|Content-Security-Policy|X-Content-Type-Options",
    "redaction": r"\.EnableRedaction\s*\(|\.AddRedaction\s*\(|AddHttpLoggingRedaction",
    "exception-handler": r"\.UseExceptionHandler\s*\(|\.AddProblemDetails\s*\(",
    "kestrel-limits": r"Limits\.\w+\s*=|ConfigureKestrel\s*\(",
    "json-strict": r"JsonSerializerOptions\.Strict|UnmappedMemberHandling|AllowDuplicateProperties",
    "request-timeouts": r"\.AddRequestTimeouts\s*\(",
    "health-checks": r"\.MapHealthChecks\s*\(",
}
DOTNET_PROJECT_SIGNALS: dict[str, str] = {
    "analysis-mode-security": r"<AnalysisModeSecurity>\s*(?:All|Recommended)",
    "warnings-as-errors": r"<TreatWarningsAsErrors>\s*true",
    "nuget-audit-disabled": r"<NuGetAudit>\s*false",
    "nuget-audit-mode": r"<NuGetAuditMode>",
    "container-publish": r"<ContainerBaseImage>|<ContainerFamily>|<EnableSdkContainerSupport>",
    "container-user": r"<ContainerUser>",
}

# Findings over C# source: rule -> (pattern, area).
DOTNET_FINDINGS: dict[str, tuple[str, str]] = {
    "jwt-audience-not-validated": (r"ValidateAudience\s*=\s*false", "authentication"),
    "jwt-issuer-not-validated": (r"ValidateIssuer\s*=\s*false", "authentication"),
    "jwt-lifetime-not-validated": (r"ValidateLifetime\s*=\s*false", "authentication"),
    "jwt-signing-key-not-validated": (r"ValidateIssuerSigningKey\s*=\s*false", "authentication"),
    "jwt-unsigned-tokens-accepted": (
        r"RequireSignedTokens\s*=\s*false|SignatureValidator\s*=",
        "authentication",
    ),
    "jwt-audience-empty": (
        r"ValidAudiences?\s*=\s*(?:\"\"|string\.Empty|\[\s*\]|null)",
        "authentication",
    ),
    "oidc-metadata-over-http": (r"RequireHttpsMetadata\s*=\s*false", "authentication"),
    "antiforgery-disabled": (r"\.DisableAntiforgery\s*\(|IgnoreAntiforgeryToken", "authentication"),
    "forwarded-headers-trust-all": (
        r"Known(?:IP)?Networks\.Clear\s*\(\)|KnownProxies\.Clear\s*\(\)|ForwardLimit\s*=\s*null",
        "deployment",
    ),
    "forwarded-headers-obsolete-known-networks": (r"\bKnownNetworks\b", "deployment"),
    "tls-validation-disabled": (
        r"ServerCertificateCustomValidationCallback\s*=[^;]*=>\s*true"
        r"|DangerousAcceptAnyServerCertificateValidator",
        "deployment",
    ),
    "cors-any-origin": (
        r"\.AllowAnyOrigin\s*\(|SetIsOriginAllowed\s*\(\s*\w*\s*=>\s*true",
        "headers",
    ),
    "raw-sql-interpolated": (
        r"(?:FromSqlRaw|ExecuteSqlRaw(?:Async)?|SqlQueryRaw)\s*(?:<[^>]*>)?\s*\(\s*(?:\$\"|[^,)]*\+)",
        "input",
    ),
    "insecure-deserialization": (
        r"\bBinaryFormatter\b|TypeNameHandling\s*=\s*TypeNameHandling\.(?!None)",
        "input",
    ),
    "unlimited-request-body": (r"MaxRequestBodySize\s*=\s*null", "abuse"),
    "weak-hash": (r"\b(?:MD5|SHA1)\.(?:Create|HashData)\s*\(", "cryptography"),
    "developer-exception-page": (r"\.UseDeveloperExceptionPage\s*\(", "logging"),
}

# --------------------------------------------------------------------------
# Secrets

SECRET_KEY_NAME = re.compile(
    r"(?i)(secret|password|passwd|pwd|api[_-]?key|apikey|access[_-]?key|private[_-]?key"
    r"|client[_-]?secret|signing[_-]?key|token|connection[_-]?string|credentials?)"
)
NOT_SECRET_KEY = re.compile(
    r"(?i)(url|uri|endpoint|path|lifetime|expiration|expiry|timeout|name|type|header|policy"
    r"|length|enabled|required|format|scheme|issuer|audience|file)$"
)
PLACEHOLDER = re.compile(
    r"^\s*$|^\$\{|^\{\{|^<.*>$|^%\w+%$|^\$\w+$|^@Microsoft\.KeyVault\(|^vault:|^secretref:"
    r"|^(?:x+|\*+|\.+|todo|tbd|none|null|false|true|redacted|replace[-_ ]?me|your[-_ ].*)$",
    re.IGNORECASE,
)
NOT_SECRET_VALUE = re.compile(r"^(?:\d+(?:[.:]\d+)*|https?://[^@\s]*)$", re.IGNORECASE)
SAMPLE_FILE = re.compile(r"(?i)example|sample|template|\.dist$")
SECRET_VALUE_PATTERNS: dict[str, re.Pattern[str]] = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})\b"),
    "slack-token": re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),
    "azure-storage-key": re.compile(r"AccountKey=[A-Za-z0-9+/]{40,}={0,2}"),
    "connection-string-password": re.compile(
        r"(?i)\b(?:password|pwd)\s*=\s*(?!\$\{|\{\{|<)[^;\"'\s]{4,}"
    ),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
}
CONFIG_SUFFIXES = {
    ".json",
    ".yaml",
    ".yml",
    ".env",
    ".config",
    ".properties",
    ".ini",
    ".toml",
    ".tfvars",
    ".bicepparam",
}
LOCK_FILES = {"package-lock.json", "packages.lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock"}
SOURCE_SUFFIXES = {".cs", ".js", ".mjs", ".cjs", ".ts", ".py", ".go", ".java", ".kt", ".rb", ".php"}
KEY_FILE_SUFFIXES = {".pfx", ".p12", ".pem", ".key", ".jks", ".keystore"}
KEY_FILE_NAMES = {"id_rsa", "id_ed25519", "id_ecdsa"}
# A key and its value, anywhere on a line: `key: value`, `key=value`, a YAML or
# compose list item (`- KEY=value`), or one pair of a single-line JSON object
# (`"Jwt": { "SigningKey": "..." }`).
SECRET_PAIR = re.compile(
    r"""(?:^|[\s{,\[])-?\s*["']?(?P<key>[A-Za-z_][\w.:-]*)["']?\s*[:=]\s*"""
    r"""(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<bare>[^\s"',{}\[\]#][^\s"',#\]]*))"""
)

# --------------------------------------------------------------------------
# Containers, infrastructure, exposure

HARDENED_BASE = re.compile(r"chiseled|distroless|chainguard|dhi\.io|wolfi|-nonroot|^scratch$", re.I)
K8S_WORKLOAD = re.compile(r"^kind:\s*(Deployment|StatefulSet|DaemonSet|Pod|Job|CronJob)\s*$", re.M)
K8S_CHECKS = {
    "runAsNonRoot": r"runAsNonRoot:\s*true",
    "readOnlyRootFilesystem": r"readOnlyRootFilesystem:\s*true",
    "allowPrivilegeEscalation-false": r"allowPrivilegeEscalation:\s*false",
    "drop-all-capabilities": r"drop:\s*(?:\[\s*[\"']?ALL|\n\s*-\s*[\"']?ALL)",
    "seccomp-runtime-default": r"type:\s*RuntimeDefault",
    "resource-limits": r"limits:",
    "service-account-token-off": r"automountServiceAccountToken:\s*false",
}
K8S_FINDINGS = {
    "k8s-privileged": r"privileged:\s*true",
    "k8s-host-namespace": r"host(?:Network|PID|IPC):\s*true",
    "k8s-host-path": r"hostPath:",
}
COMPOSE_FINDINGS = {
    "compose-privileged": r"privileged:\s*true",
    "compose-docker-socket": r"/var/run/docker\.sock",
    "compose-host-network": r"network_mode:\s*[\"']?host",
}
YAML = {".yml", ".yaml"}
# Configuration anywhere (Dockerfile, manifests, settings) that turns a control off.
CONFIG_FINDINGS: dict[str, tuple[str, str]] = {
    # Clears KnownProxies and KnownIPNetworks: every upstream address is trusted.
    "forwarded-headers-env-trust-all": (
        r"(?:ASPNETCORE|DOTNET)_FORWARDEDHEADERS_ENABLED[\"']?\s*[:=]\s*[\"']?true"
        r"|[\"']?ForwardedHeaders_Enabled[\"']?\s*:\s*[\"']?true",
        "deployment",
    ),
}
EXPOSURE_PATTERNS: dict[str, tuple[str, set[str]]] = {
    "kubernetes-ingress": (r"^kind:\s*(?:Ingress|Gateway|HTTPRoute)\s*$", YAML),
    "kubernetes-load-balancer": (r"type:\s*LoadBalancer", YAML),
    "azure-front-door-or-app-gateway": (
        r"Microsoft\.(?:Cdn/profiles|Network/frontDoors|Network/applicationGateways)",
        {".bicep", ".json"},
    ),
    "container-apps-external-ingress": (r"external:\s*true", {".bicep"}),
    "public-ip": (
        r"Microsoft\.Network/publicIPAddresses|aws_eip|aws_lb\b|google_compute_global_address",
        {".bicep", ".tf", ".json"},
    ),
}


def iter_files(root: Path) -> list[Path]:
    """Files under root, skipping build output and dependency folders, bounded."""
    found: list[Path] = []
    stack = [root]
    while stack and len(found) < MAX_FILES:
        folder = stack.pop()
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                if entry.name not in SKIPPED_DIRS:
                    stack.append(entry)
            elif entry.is_file():
                found.append(entry)
    return found


def _read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _add(signals: dict[str, list[str]], name: str, rel: str) -> None:
    files = signals.setdefault(name, [])
    if rel not in files:
        files.append(rel)


class Report:
    """Files of the application and what was found in them."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files = iter_files(root)
        self.findings: list[dict] = []
        self.secrets: list[dict] = []

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def finding(self, rule: str, area: str, path: Path, line: int | None, note: str = "") -> None:
        item: dict = {"rule": rule, "area": area, "file": self.rel(path)}
        if line is not None:
            item["line"] = line
        if note:
            item["note"] = note
        self.findings.append(item)

    def scan_patterns(self, path: Path, text: str, rules: dict[str, tuple[str, str]]) -> None:
        for rule, (pattern, area) in rules.items():
            for match in re.finditer(pattern, text):
                self.finding(rule, area, path, _line_of(text, match.start()))


# --------------------------------------------------------------------------
# .NET


def detect_dotnet(report: Report) -> dict | None:
    if not any(f.suffix in {".csproj", ".sln", ".slnx"} for f in report.files):
        return None
    info: dict = {"markers": [], "web_projects": [], "module": "full"}
    signals: dict[str, list[str]] = {}
    packages: set[str] = set()
    frameworks: set[str] = set()
    for path in report.files:
        rel = report.rel(path)
        if path.suffix in {".csproj", ".sln", ".slnx"}:
            info["markers"].append(rel)
        if path.suffix == ".csproj" or path.name in {
            "Directory.Build.props",
            "Directory.Packages.props",
        }:
            text = _read(path)
            if path.suffix == ".csproj" and re.search(
                r'Sdk="Microsoft\.NET\.Sdk\.Web"|Include="Microsoft\.AspNetCore\.App"', text
            ):
                info["web_projects"].append(rel)
            for match in re.finditer(r"<TargetFrameworks?>([^<]+)<", text):
                frameworks.update(t.strip() for t in match.group(1).split(";") if t.strip())
            packages.update(re.findall(r'<Package(?:Reference|Version)\s+Include="([^"]+)"', text))
            for signal, pattern in DOTNET_PROJECT_SIGNALS.items():
                if re.search(pattern, text, re.I):
                    _add(signals, signal, rel)
        elif path.name.lower() == "nuget.config":
            text = _read(path)
            if "<packageSourceMapping" in text:
                _add(signals, "package-source-mapping", rel)
            if "<trustedSigners" in text:
                _add(signals, "trusted-signers", rel)
        elif path.suffix == ".cs":
            text = _read(path)
            for signal, pattern in DOTNET_CODE_SIGNALS.items():
                if re.search(pattern, text):
                    _add(signals, signal, rel)
            report.scan_patterns(path, text, DOTNET_FINDINGS)
    if not _targets_net10_or_later(frameworks):
        # KnownIPNetworks, the replacement, only exists from .NET 10.
        report.findings = [
            f for f in report.findings if f["rule"] != "forwarded-headers-obsolete-known-networks"
        ]
    if "jwt-bearer" in signals and not _audience_configured(report):
        for rel in signals["jwt-bearer"]:
            report.finding(
                "jwt-audience-not-configured",
                "authentication",
                report.root / rel,
                None,
                "AddJwtBearer without Audience, ValidAudience or ValidAudiences in code or "
                "appsettings: confirm the audience is validated",
            )
    schemes = [
        s for s in ("jwt-bearer", "openid-connect", "cookie-auth", "identity") if s in signals
    ]
    if schemes and "fallback-policy" not in signals:
        report.finding(
            "no-fallback-policy",
            "authorization",
            report.root / signals[schemes[0]][0],
            None,
            "authentication is configured but no fallback policy: endpoints are anonymous "
            "unless each one requires authorization",
        )
    info["target_frameworks"] = sorted(frameworks)
    info["packages"] = sorted(packages)
    info["signals"] = dict(sorted(signals.items()))
    return info


def _targets_net10_or_later(frameworks: set[str]) -> bool:
    """True when one target framework is net10.0 or later (net10.0, net11.0-windows...)."""
    for tfm in frameworks:
        match = re.match(r"net(\d+)\.\d", tfm)
        if match and int(match.group(1)) >= 10:
            return True
    return False


def _audience_configured(report: Report) -> bool:
    """True when an audience is set in C# or in an appsettings file."""
    pattern = re.compile(r"\b(?:Valid)?Audiences?\b[\"']?\s*[:=]")
    return any(
        pattern.search(_read(path))
        for path in report.files
        if path.suffix == ".cs" or (path.name.startswith("appsettings") and path.suffix == ".json")
    )


# --------------------------------------------------------------------------
# Node and Python (partial modules: see references/ecosystems/)


def detect_node(report: Report) -> dict | None:
    manifests = [f for f in report.files if f.name == "package.json"]
    if not manifests:
        return None
    frameworks: set[str] = set()
    security: set[str] = set()
    for path in manifests:
        try:
            package = json.loads(_read(path) or "{}")
        except json.JSONDecodeError:
            continue
        if not isinstance(package, dict):
            continue
        names: set[str] = set()
        for field in ("dependencies", "devDependencies"):
            section = package.get(field)
            if isinstance(section, dict):
                names.update(k for k in section if isinstance(k, str))
        frameworks |= names & NODE_FRAMEWORKS
        security |= names & NODE_SECURITY_PACKAGES
    return {
        "markers": [report.rel(p) for p in manifests],
        "frameworks": sorted(frameworks),
        "security_packages": sorted(security),
        "module": "partial",
    }


def detect_python(report: Report) -> dict | None:
    markers: list[str] = []
    names: set[str] = set()
    for path in report.files:
        if path.name == "pyproject.toml" or re.fullmatch(r"requirements.*\.txt", path.name):
            markers.append(report.rel(path))
            pattern = (
                r"[\"']([A-Za-z0-9][A-Za-z0-9._-]*)"
                if path.suffix == ".toml"
                else r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)"
            )
            for match in re.finditer(pattern, _read(path), re.M):
                names.add(match.group(1).lower().replace("_", "-"))
    if not markers:
        return None
    signals: dict[str, list[str]] = {}
    for path in report.files:
        if path.name != "settings.py" and not path.match("*/settings/*.py"):
            continue
        text = _read(path)
        rel = report.rel(path)
        for match in re.finditer(r"^DEBUG\s*=\s*True", text, re.M):
            report.finding("django-debug-true", "deployment", path, _line_of(text, match.start()))
        for match in re.finditer(r"ALLOWED_HOSTS\s*=\s*\[\s*[\"']\*[\"']", text):
            report.finding(
                "django-allowed-hosts-any", "deployment", path, _line_of(text, match.start())
            )
        for setting in ("SECURE_HSTS_SECONDS", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"):
            if setting in text:
                _add(signals, setting.lower().replace("_", "-"), rel)
    return {
        "markers": markers,
        "frameworks": sorted(names & PYTHON_FRAMEWORKS),
        "security_packages": sorted(names & PYTHON_SECURITY_PACKAGES),
        "signals": signals,
        "module": "partial",
    }


# --------------------------------------------------------------------------
# Containers, infrastructure, exposure


def _stages(text: str) -> list[dict]:
    """Split a Dockerfile into stages: base image, alias and USER lines of each."""
    pattern = re.compile(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?", re.M | re.I)
    matches = list(pattern.finditer(text))
    stages = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        stages.append(
            {
                "image": match.group(1),
                "alias": (match.group(2) or "").lower(),
                "users": re.findall(r"^\s*USER\s+(\S+)", text[match.start() : end], re.M | re.I),
            }
        )
    return stages


def detect_dockerfile(report: Report, path: Path) -> dict:
    text = _read(path)
    stages = _stages(text)
    by_alias = {s["alias"]: s for s in stages if s["alias"]}
    external = [s["image"] for s in stages if s["image"].lower() not in by_alias]
    # Follow the final stage back through the stages it is built FROM: the
    # effective user is the last USER on that chain, the base its first image.
    final_user = None
    final_base = ""
    stage = stages[-1] if stages else None
    seen: set[str] = set()
    while stage is not None:
        if final_user is None and stage["users"]:
            final_user = stage["users"][-1]
        parent = stage["image"].lower()
        if parent in by_alias and parent not in seen:
            seen.add(parent)
            stage = by_alias[parent]
        else:
            final_base = stage["image"]
            stage = None
    hardened = bool(HARDENED_BASE.search(final_base))
    item = {
        "path": report.rel(path),
        "base_images": external,
        "final_base": final_base,
        "hardened_base": hardened,
        "final_user": final_user,
        "pinned_by_digest": bool(external) and all("@sha256:" in i for i in external),
        "healthcheck": bool(re.search(r"^\s*HEALTHCHECK\s", text, re.M | re.I)),
    }
    if final_user in {"root", "0", "0:0"} or (final_user is None and not hardened):
        note = "no USER in the final stage" if final_user is None else f"USER {final_user}"
        report.finding("container-runs-as-root", "containers", path, None, note)
    for image in external:
        if "$" in image or "@sha256:" in image or image.lower() == "scratch":
            continue
        if ":" not in image.rsplit("/", 1)[-1] or image.endswith(":latest"):
            report.finding("container-base-unpinned", "containers", path, None, image)
    for match in re.finditer(r"^\s*ADD\s+https?://", text, re.M | re.I):
        report.finding(
            "container-add-remote-url", "containers", path, _line_of(text, match.start())
        )
    for match in re.finditer(r"(?:curl|wget)[^\n|]*\|\s*(?:ba)?sh\b", text):
        report.finding("container-pipe-to-shell", "containers", path, _line_of(text, match.start()))
    for match in re.finditer(r"^\s*(?:ENV|ARG)\s+(\w+)", text, re.M | re.I):
        if SECRET_KEY_NAME.search(match.group(1)):
            line = _line_of(text, match.start())
            report.finding("container-secret-in-env-or-arg", "secrets", path, line, match.group(1))
    return item


def _is_dockerfile(path: Path) -> bool:
    name = path.name.lower()
    return (
        name in {"dockerfile", "containerfile"}
        or name.startswith("dockerfile.")
        or name.endswith(".dockerfile")
    )


def detect_containers(report: Report) -> dict:
    dockerfiles = []
    compose = []
    kubernetes = []
    network_policy = False
    for path in report.files:
        if _is_dockerfile(path):
            dockerfiles.append(detect_dockerfile(report, path))
            continue
        if path.suffix not in YAML:
            continue
        text = _read(path)
        if re.match(r"(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml$", path.name.lower()):
            compose.append(report.rel(path))
            for rule, pattern in COMPOSE_FINDINGS.items():
                for match in re.finditer(pattern, text):
                    report.finding(rule, "containers", path, _line_of(text, match.start()))
        if re.search(r"^kind:\s*NetworkPolicy\s*$", text, re.M):
            network_policy = True
        if "apiVersion:" in text and K8S_WORKLOAD.search(text):
            present = [check for check, pattern in K8S_CHECKS.items() if re.search(pattern, text)]
            missing = [check for check in K8S_CHECKS if check not in present]
            kubernetes.append({"path": report.rel(path), "present": present, "missing": missing})
            for rule, pattern in K8S_FINDINGS.items():
                for match in re.finditer(pattern, text):
                    report.finding(rule, "deployment", path, _line_of(text, match.start()))
    return {
        "dockerfiles": dockerfiles,
        "compose": compose,
        "kubernetes": kubernetes,
        "network_policy": network_policy,
        "helm_charts": [report.rel(p) for p in report.files if p.name == "Chart.yaml"],
    }


IAC_MARKERS: dict[str, tuple[set[str], set[str]]] = {
    # tool: (suffixes, file names)
    "bicep": ({".bicep"}, set()),
    "terraform": ({".tf"}, set()),
    "pulumi": (set(), {"Pulumi.yaml", "Pulumi.yml"}),
    "kustomize": (set(), {"kustomization.yaml", "kustomization.yml"}),
    "cdk": (set(), {"cdk.json"}),
    "cloudflare": (set(), {"wrangler.toml", "wrangler.jsonc", "wrangler.json"}),
}


def detect_iac(report: Report) -> dict[str, list[str]]:
    iac: dict[str, list[str]] = {}
    for path in report.files:
        for tool, (suffixes, names) in IAC_MARKERS.items():
            if path.suffix in suffixes or path.name in names:
                iac.setdefault(tool, []).append(report.rel(path))
    return iac


def detect_config_findings(report: Report) -> None:
    for path in report.files:
        if _is_dockerfile(path) or _is_config(path) or path.suffix in {".bicep", ".tf"}:
            report.scan_patterns(path, _read(path), CONFIG_FINDINGS)


def detect_exposure(report: Report) -> list[dict]:
    hints = []
    for path in report.files:
        candidates = [
            (hint, pattern)
            for hint, (pattern, suffixes) in EXPOSURE_PATTERNS.items()
            if path.suffix in suffixes
        ]
        if not candidates:
            continue
        text = _read(path)
        for hint, pattern in candidates:
            if re.search(pattern, text, re.M):
                hints.append({"hint": hint, "file": report.rel(path)})
    return hints


# --------------------------------------------------------------------------
# Secrets: never record a value


def _is_config(path: Path) -> bool:
    name = path.name.lower()
    if name in LOCK_FILES:
        return False
    return path.suffix.lower() in CONFIG_SUFFIXES or name.startswith(".env")


def detect_secrets(report: Report) -> None:
    for path in report.files:
        rel = report.rel(path)
        if path.suffix.lower() in KEY_FILE_SUFFIXES or path.name in KEY_FILE_NAMES:
            report.secrets.append({"kind": "key-file", "file": rel})
            continue
        is_config = _is_config(path)
        if not is_config and path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        text = _read(path)
        if not text:
            continue
        lines_found: set[int] = set()
        for kind, pattern in SECRET_VALUE_PATTERNS.items():
            if kind == "connection-string-password" and not is_config:
                continue
            for match in pattern.finditer(text):
                line = _line_of(text, match.start())
                lines_found.add(line)
                report.secrets.append({"kind": kind, "file": rel, "line": line})
        if not is_config:
            continue
        sample = bool(SAMPLE_FILE.search(path.name))
        for number, line in enumerate(text.splitlines(), start=1):
            if number in lines_found:
                continue
            keys_on_line: set[str] = set()
            for pair in SECRET_PAIR.finditer(line):
                key = pair.group("key")
                value = next(
                    (pair.group(g) for g in ("dq", "sq", "bare") if pair.group(g) is not None), ""
                ).strip()
                if pair.group("bare") is not None:
                    value = value.rstrip("}")
                if key in keys_on_line or not SECRET_KEY_NAME.search(key):
                    continue
                if NOT_SECRET_KEY.search(key):
                    continue
                if PLACEHOLDER.search(value) or NOT_SECRET_VALUE.search(value):
                    continue
                keys_on_line.add(key)
                item = {"kind": "literal-value", "file": rel, "line": number, "key": key}
                if sample:
                    item["sample_file"] = True
                report.secrets.append(item)


# --------------------------------------------------------------------------
# What /repo:init owns, verified only


def detect_repo_init(report: Report) -> dict:
    def exists(*names: str) -> bool:
        return any((report.root / n).exists() for n in names)

    workflows = [
        p
        for p in report.files
        if p.parent.as_posix().endswith(".github/workflows") and p.suffix in YAML
    ]
    texts = [_read(p) for p in workflows]
    unpinned = 0
    for text in texts:
        for match in re.finditer(r"uses:\s*[\"']?([^\s\"'#]+)", text):
            ref = match.group(1)
            if not ref.startswith(("./", "docker://")) and not re.search(r"@[0-9a-f]{40}$", ref):
                unpinned += 1
    all_text = "\n".join(texts)
    return {
        "security_policy": exists("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md"),
        "code_scanning": bool(re.search(r"github/codeql-action|semgrep", all_text)),
        "scorecard": "ossf/scorecard-action" in all_text,
        "dependency_updates": exists(
            "renovate.json",
            "renovate.json5",
            ".github/renovate.json",
            ".renovaterc",
            ".github/dependabot.yml",
            ".github/dependabot.yaml",
        ),
        "workflows": len(workflows),
        "actions_not_pinned_by_sha": unpinned,
        "image_scanning": bool(re.search(r"trivy|grype|docker/scout-action", all_text, re.I)),
    }


# --------------------------------------------------------------------------


def detect(root: Path) -> dict:
    report = Report(root)
    ecosystems: dict[str, dict] = {}
    detectors = (("dotnet", detect_dotnet), ("node", detect_node), ("python", detect_python))
    for name, detector in detectors:
        found = detector(report)
        if found:
            ecosystems[name] = found
    for name, markers in OTHER_ECOSYSTEMS.items():
        hits = [report.rel(p) for p in report.files if p.name in markers]
        if hits:
            ecosystems[name] = {"markers": hits, "module": "none"}
    containers = detect_containers(report)
    iac = detect_iac(report)
    exposure = detect_exposure(report)
    detect_config_findings(report)
    detect_secrets(report)
    report.findings.sort(key=lambda f: (f["area"], f["file"], f.get("line", 0), f["rule"]))
    return {
        "root": str(root),
        "files_scanned": len(report.files),
        "truncated": len(report.files) >= MAX_FILES,
        "ecosystems": ecosystems,
        "containers": containers,
        "iac": iac,
        "exposure_hints": exposure,
        "secrets": report.secrets,
        "findings": report.findings,
        "repo_init": detect_repo_init(report),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="application root")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2
    json.dump(detect(root), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
