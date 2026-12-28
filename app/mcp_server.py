"""MCP server: the same template operations as LLM-callable tools.

Run over Streamable HTTP:  python -m app.mcp_server
"""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer

from app.domain import Category, RenderError, Template, render, validate
from app.store import DuplicateTemplate, TemplateStore


def build_server(store: TemplateStore | None = None) -> MCPServer:
    store = store or TemplateStore()
    mcp = MCPServer(
        "message-templates",
        instructions=(
            "Tools for business-messaging templates. Always call validate_template before "
            "create_template and fix every violation it reports."
        ),
    )

    def _t(name: str, language: str, category: str, body: str, buttons: list[str] | None) -> Template:
        return Template(name, language, Category(category.upper()), body, tuple(buttons or []))

    @mcp.tool()
    def validate_template(
        name: str, category: str, body: str, language: str = "en", buttons: list[str] | None = None
    ) -> dict[str, Any]:
        """Check a template against the platform rules. Returns valid=true or the list of violations."""
        v = validate(_t(name, language, category, body, buttons))
        return {"valid": not v, "violations": [{"rule": x.rule, "message": x.message} for x in v]}

    @mcp.tool()
    def create_template(
        name: str, category: str, body: str, language: str = "en", buttons: list[str] | None = None
    ) -> dict[str, Any]:
        """Store a template. Refused with the violations if it breaks any rule."""
        t = _t(name, language, category, body, buttons)
        v = validate(t)
        if v:
            return {"created": False, "violations": [{"rule": x.rule, "message": x.message} for x in v]}
        try:
            store.add(t)
        except DuplicateTemplate as e:
            return {"created": False, "error": str(e)}
        return {"created": True, "name": t.name, "language": t.language}

    @mcp.tool()
    def list_templates(category: str | None = None) -> list[dict[str, Any]]:
        """List stored templates, optionally for one category (MARKETING, UTILITY, AUTHENTICATION)."""
        cat = Category(category.upper()) if category else None
        return [
            {"name": t.name, "language": t.language, "category": t.category.value, "body": t.body}
            for t in store.list(cat)
        ]

    @mcp.tool()
    def render_template(name: str, params: list[str], language: str = "en") -> dict[str, Any]:
        """Fill a stored template's {{n}} placeholders with params, in order."""
        t = store.get(name, language)
        if not t:
            return {"error": "template not found"}
        try:
            return {"text": render(t, params)}
        except RenderError as e:
            return {"error": str(e)}

    return mcp


if __name__ == "__main__":
    build_server().run(transport="streamable-http")
