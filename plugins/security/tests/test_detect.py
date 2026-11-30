"""Tests for skills/harden/scripts/detect.py (no network, no commands)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "harden" / "scripts" / "detect.py"
spec = importlib.util.spec_from_file_location("harden_detect", SCRIPT)
detect = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = detect
spec.loader.exec_module(detect)

WEB_PROJECT = (
    '<Project Sdk="Microsoft.NET.Sdk.Web"><PropertyGroup>'
    "<TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>"
)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def rules(result: dict) -> set[str]:
    return {f["rule"] for f in result["findings"]}


def test_dotnet_api_with_weak_jwt_validation(tmp_path):
    write(tmp_path / "Api.slnx", "<Solution />")
    write(tmp_path / "src/Api/Api.csproj", WEB_PROJECT)
    write(
        tmp_path / "src/Api/Program.cs",
        """
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddAuthentication().AddJwtBearer(o =>
{
    o.Authority = "https://id.example.com";
    o.TokenValidationParameters = new() { ValidateAudience = false };
});
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.AllowAnyOrigin()));
var app = builder.Build();
app.UseHsts();
app.MapGet("/orders/{id}", (int id, Db db) =>
    db.Orders.FromSqlRaw($"SELECT * FROM Orders WHERE Id = {id}"));
app.Run();
""",
    )
    result = detect.detect(tmp_path)
    dotnet = result["ecosystems"]["dotnet"]
    assert dotnet["web_projects"] == ["src/Api/Api.csproj"]
    assert dotnet["target_frameworks"] == ["net10.0"]
    assert {"jwt-bearer", "cors", "hsts"} <= set(dotnet["signals"])
    found = rules(result)
    assert {
        "jwt-audience-not-validated",
        "jwt-audience-not-configured",
        "no-fallback-policy",
        "cors-any-origin",
        "raw-sql-interpolated",
    } <= found
    jwt = next(f for f in result["findings"] if f["rule"] == "jwt-audience-not-validated")
    assert jwt["area"] == "authentication"
    assert jwt["file"] == "src/Api/Program.cs"
    assert jwt["line"] == 6


def test_audience_in_appsettings_and_fallback_policy_are_recognized(tmp_path):
    write(tmp_path / "Api.csproj", WEB_PROJECT)
    write(
        tmp_path / "Program.cs",
        "builder.Services.AddAuthentication().AddJwtBearer();\n"
        "builder.Services.AddAuthorizationBuilder().SetFallbackPolicy(policy);\n",
    )
    write(
        tmp_path / "appsettings.json",
        json.dumps(
            {"Authentication": {"Schemes": {"Bearer": {"ValidAudiences": ["orders-api"]}}}},
            indent=2,
        ),
    )
    result = detect.detect(tmp_path)
    assert "jwt-audience-not-configured" not in rules(result)
    assert "no-fallback-policy" not in rules(result)
    assert "fallback-policy" in result["ecosystems"]["dotnet"]["signals"]


def test_project_signals(tmp_path):
    write(tmp_path / "App.csproj", WEB_PROJECT)
    write(
        tmp_path / "Directory.Build.props",
        "<Project><PropertyGroup><AnalysisModeSecurity>All</AnalysisModeSecurity>"
        "<TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>",
    )
    write(tmp_path / "nuget.config", "<configuration><packageSourceMapping /></configuration>")
    signals = detect.detect(tmp_path)["ecosystems"]["dotnet"]["signals"]
    assert {"analysis-mode-security", "warnings-as-errors", "package-source-mapping"} <= set(
        signals
    )


def test_secret_values_are_never_printed(tmp_path):
    secret = "Sup3rS3cretValue!"
    write(
        tmp_path / "appsettings.json",
        json.dumps(
            {
                "ConnectionStrings": {"Db": f"Host=db;Username=app;Password={secret}"},
                "Auth": {
                    "ClientSecret": secret,
                    "TokenLifetime": "00:05:00",
                    "Authority": "https://x",
                },
                "Payments": {"ApiKey": "${PAYMENTS_API_KEY}"},
            },
            indent=2,
        ),
    )
    write(tmp_path / ".env.example", "API_KEY=changeme-local-only\n")
    write(tmp_path / "certs/dev.pfx", "binary")
    result = detect.detect(tmp_path)
    output = json.dumps(result)
    assert secret not in output
    assert "changeme-local-only" not in output
    kinds = {(s["kind"], s.get("key")) for s in result["secrets"]}
    assert ("connection-string-password", None) in kinds
    assert ("literal-value", "ClientSecret") in kinds
    assert ("key-file", None) in kinds
    keys = {s.get("key") for s in result["secrets"]}
    assert "TokenLifetime" not in keys and "ApiKey" not in keys
    sample = next(s for s in result["secrets"] if s["file"] == ".env.example")
    assert sample["sample_file"] is True


def test_secrets_in_compose_lists_and_single_line_json(tmp_path):
    secret = "Pg-Pa55word-xyz"
    key = "k3y-Value-0123456789"
    write(
        tmp_path / "compose.yaml",
        "services:\n  db:\n    environment:\n"
        f"      - POSTGRES_PASSWORD={secret}\n"
        "      - POSTGRES_USER=app\n"
        "      - API_TOKEN=${API_TOKEN}\n",
    )
    write(
        tmp_path / "appsettings.Production.json",
        '{ "Jwt": { "SigningKey": "' + key + '", "Issuer": "https://idp" } }\n',
    )
    result = detect.detect(tmp_path)
    output = json.dumps(result)
    assert secret not in output and key not in output
    found = {(s["file"], s.get("key")) for s in result["secrets"]}
    assert ("compose.yaml", "POSTGRES_PASSWORD") in found
    assert ("appsettings.Production.json", "SigningKey") in found
    assert ("compose.yaml", "API_TOKEN") not in found
    assert ("compose.yaml", "POSTGRES_USER") not in found


def test_malformed_package_json_is_skipped(tmp_path):
    write(tmp_path / "a/package.json", "[]")
    write(tmp_path / "b/package.json", json.dumps({"dependencies": None, "devDependencies": []}))
    write(tmp_path / "c/package.json", "{not json")
    write(tmp_path / "d/package.json", json.dumps({"dependencies": {"express": "^5"}}))
    node = detect.detect(tmp_path)["ecosystems"]["node"]
    assert node["frameworks"] == ["express"]
    assert len(node["markers"]) == 4


def test_obsolete_known_networks_only_flagged_from_net10(tmp_path):
    code = 'options.KnownNetworks.Add(new IPNetwork(IPAddress.Parse("10.0.0.0"), 8));\n'
    write(tmp_path / "old/Old.csproj", WEB_PROJECT.replace("net10.0", "net9.0"))
    write(tmp_path / "old/Program.cs", code)
    assert "forwarded-headers-obsolete-known-networks" not in rules(detect.detect(tmp_path))
    write(tmp_path / "new/New.csproj", WEB_PROJECT)
    assert "forwarded-headers-obsolete-known-networks" in rules(detect.detect(tmp_path))


def test_dockerfile_user_follows_stage_chain(tmp_path):
    write(
        tmp_path / "src/Api/Dockerfile",
        "FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS base\n"
        "USER $APP_UID\n"
        "FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build\n"
        "RUN dotnet publish -o /app\n"
        "FROM base AS final\n"
        "COPY --from=build /app .\n",
    )
    write(
        tmp_path / "worker/Dockerfile",
        "FROM python\n"
        "ADD https://example.com/x.sh /x.sh\n"
        "ENV ASPNETCORE_FORWARDEDHEADERS_ENABLED=true\n",
    )
    write(
        tmp_path / "chiseled/Dockerfile",
        "FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled@sha256:" + "a" * 64 + "\n",
    )
    result = detect.detect(tmp_path)
    files = {d["path"]: d for d in result["containers"]["dockerfiles"]}
    api = files["src/Api/Dockerfile"]
    assert api["final_user"] == "$APP_UID"
    assert api["final_base"] == "mcr.microsoft.com/dotnet/aspnet:10.0"
    assert files["chiseled/Dockerfile"]["hardened_base"] is True
    assert files["chiseled/Dockerfile"]["pinned_by_digest"] is True
    root_findings = {f["file"] for f in result["findings"] if f["rule"] == "container-runs-as-root"}
    assert root_findings == {"worker/Dockerfile"}
    assert {
        "container-base-unpinned",
        "container-add-remote-url",
        "forwarded-headers-env-trust-all",
    } <= rules(result)


def test_kubernetes_compose_and_exposure(tmp_path):
    write(
        tmp_path / "deploy/api.yaml",
        "apiVersion: apps/v1\nkind: Deployment\nspec:\n  template:\n    spec:\n"
        "      containers:\n        - name: api\n          securityContext:\n"
        "            runAsNonRoot: true\n            privileged: true\n"
        "---\napiVersion: networking.k8s.io/v1\nkind: Ingress\n",
    )
    write(
        tmp_path / "compose.yaml",
        "services:\n  app:\n    volumes:\n      - /var/run/docker.sock:/var/run/docker.sock\n",
    )
    result = detect.detect(tmp_path)
    workload = result["containers"]["kubernetes"][0]
    assert "runAsNonRoot" in workload["present"]
    assert "readOnlyRootFilesystem" in workload["missing"]
    assert result["containers"]["network_policy"] is False
    assert {"k8s-privileged", "compose-docker-socket"} <= rules(result)
    assert {"hint": "kubernetes-ingress", "file": "deploy/api.yaml"} in result["exposure_hints"]


def test_node_python_and_other_ecosystems(tmp_path):
    write(
        tmp_path / "web/package.json",
        json.dumps({"dependencies": {"express": "^5", "helmet": "^8"}}),
    )
    write(
        tmp_path / "svc/pyproject.toml", '[project]\ndependencies = ["fastapi>=0.120", "PyJWT"]\n'
    )
    write(tmp_path / "svc/app/settings.py", "DEBUG = True\nALLOWED_HOSTS = ['*']\n")
    write(tmp_path / "tools/go.mod", "module x\n")
    result = detect.detect(tmp_path)
    ecosystems = result["ecosystems"]
    assert ecosystems["node"]["frameworks"] == ["express"]
    assert ecosystems["node"]["security_packages"] == ["helmet"]
    assert ecosystems["python"]["frameworks"] == ["fastapi"]
    assert ecosystems["python"]["security_packages"] == ["pyjwt"]
    assert ecosystems["go"]["module"] == "none"
    assert {"django-debug-true", "django-allowed-hosts-any"} <= rules(result)


def test_repo_init_items_are_reported(tmp_path):
    write(tmp_path / "SECURITY.md", "# Security")
    write(
        tmp_path / ".github/workflows/ci.yml",
        "jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v6\n"
        "      - uses: github/codeql-action/init@" + "b" * 40 + " # v4\n",
    )
    repo = detect.detect(tmp_path)["repo_init"]
    assert repo["security_policy"] is True
    assert repo["code_scanning"] is True
    assert repo["actions_not_pinned_by_sha"] == 1
    assert repo["dependency_updates"] is False


def test_main_prints_json_and_rejects_missing_root(tmp_path, capsys):
    assert detect.main(["--root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["ecosystems"] == {}
    assert detect.main(["--root", str(tmp_path / "missing")]) == 2
