from pathlib import Path

from fastapi.routing import APIRoute
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects import postgresql

from app.main import app
from app.models.announcement import Base

DOCS = Path(__file__).resolve().parents[2] / "docs"
spec = app.openapi()

API_INTRO = """# API

Base URL: `/api/v1`. Interactive schema: `http://localhost:8000/docs` (development).

## Authentication
`POST /auth/login` sets `access_token` and `refresh_token` (HttpOnly) and `csrf_token` cookies. Every POST, PUT, PATCH and DELETE after login must send `X-CSRF-Token` equal to the `csrf_token` cookie. On 401, call `POST /auth/refresh` once (one request at a time: reusing a rotated refresh token revokes the session), then retry.

## Conventions
- Paged lists accept `page`, `limit` (1-100), `search`, `sort_by`, `sort_order` and return `{items, pagination}`.
- Message and notification feeds accept `before` and `limit` and return `{items, next_cursor}`.
- Errors are `{"detail": ...}` with 401, 403, 404, 409, 413, 415, 422 or 429.
- "Signed in" endpoints may apply further record-level rules.

## WebSocket
`/api/v1/ws` uses the access cookie and requires `Origin` to equal `FRONTEND_URL`. Send `{"type":"ping"}` every 25 seconds, and `typing` or `delivered` with `conversation_id`. The server sends `{type, data}` for `message`, `typing`, `delivered`, `read` and `notification`.

## Example
```bash
curl -c jar -H 'Content-Type: application/json' -d '{"email":"admin@example.com","password":"YOUR_PASSWORD"}' http://localhost:8000/api/v1/auth/login
curl -b jar http://localhost:8000/api/v1/auth/me
```

## Endpoints
"""


def permissions(dependant) -> set[str]:
    found = set()
    for child in dependant.dependencies:
        name = getattr(child.call, "__qualname__", "")
        if name.startswith(("require_permissions", "require_roles")):
            found.update(*(cell.cell_contents for cell in child.call.__closure__))
        found |= permissions(child)
    return found


def signed_in(dependant) -> bool:
    return any(getattr(c.call, "__name__", "") == "get_current_user" or signed_in(c)
               for c in dependant.dependencies)


def shape(schema: dict) -> str:
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        fields = spec["components"]["schemas"][name].get("properties", {})
        return f"`{name}` ({', '.join(fields)})"
    if "items" in schema:
        return f"list of {shape(schema['items'])}"
    return schema.get("type", "object")


def api() -> str:
    out = [API_INTRO]
    for route in (r for r in app.routes if isinstance(r, APIRoute)):
        for method in sorted(route.methods):
            operation = spec["paths"][route.path_format][method.lower()]
            need = permissions(route.dependant)
            access = ", ".join(sorted(need)) or ("Signed in" if signed_in(route.dependant) else "Public")
            out.append(f"### {method} `{route.path_format}`\n- Access: {access}")
            params = [p["name"] for p in operation.get("parameters", [])]
            if params:
                out.append(f"- Parameters: {', '.join(params)}")
            for content in operation.get("requestBody", {}).get("content", {}).values():
                out.append(f"- Request: {shape(content['schema'])}")
            for code, response in operation["responses"].items():
                if code.startswith("2"):
                    body = response.get("content", {}).get("application/json", {}).get("schema")
                    out.append(f"- Response {code}: {shape(body) if body else 'no schema'}")
            out.append("")
    return "\n".join(out)


def database() -> str:
    tables = Base.metadata.sorted_tables
    out = ["# Database\n\n## Migrations\n`alembic upgrade head` applies them (the backend container does this "
           "on start). For a change, edit the model, run `alembic revision --autogenerate -m \"message\"`, "
           "review the file, then upgrade.\n\n## ER diagram\n```mermaid\nerDiagram"]
    for table in tables:
        for fk in sorted(table.foreign_keys, key=lambda f: f.parent.name):
            out.append(f"  {fk.column.table.name} ||--o{{ {table.name} : {fk.parent.name}")
    out.append("```\n\n## Tables")
    for table in tables:
        out.append(f"\n### {table.name}\n| Column | Type | Null | Key |\n|---|---|---|---|")
        for column in table.columns:
            keys = (["PK"] if column.primary_key else []) + (["unique"] if column.unique else [])
            keys += [f"FK {f.target_fullname}" for f in column.foreign_keys]
            kind = column.type.compile(dialect=postgresql.dialect())
            out.append(f"| {column.name} | {kind} | {'yes' if column.nullable else 'no'} | {', '.join(keys)} |")
        extra = [f"Unique: {', '.join(c.name for c in u.columns)}" for u in table.constraints
                 if isinstance(u, UniqueConstraint) and len(u.columns) > 1]
        extra += [f"Index: {', '.join(c.name for c in i.columns)}" for i in table.indexes]
        out.extend(f"\n{line}" for line in sorted(extra))
    return "\n".join(out) + "\n"


(DOCS / "apis.md").write_text(api())
(DOCS / "database.md").write_text(database())
