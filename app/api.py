"""REST API (FastAPI)."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.domain import Category, RenderError, Template, render, validate
from app.store import DuplicateTemplate, TemplateStore


class TemplateIn(BaseModel):
    name: str
    language: str = "en"
    category: Category
    body: str
    buttons: list[str] = Field(default_factory=list)

    def to_domain(self) -> Template:
        return Template(self.name, self.language, self.category, self.body, tuple(self.buttons))


class TemplateOut(TemplateIn):
    @classmethod
    def of(cls, t: Template) -> TemplateOut:
        return cls(name=t.name, language=t.language, category=t.category, body=t.body, buttons=list(t.buttons))


class ViolationOut(BaseModel):
    rule: str
    message: str


class ValidationOut(BaseModel):
    valid: bool
    violations: list[ViolationOut]


class RenderIn(BaseModel):
    language: str = "en"
    params: list[str]


class RenderOut(BaseModel):
    text: str


def get_store(request: Request) -> TemplateStore:
    return request.app.state.store


Store = Annotated[TemplateStore, Depends(get_store)]


def create_app(store: TemplateStore | None = None) -> FastAPI:
    app = FastAPI(title="message-templates-service", version="0.1.0")
    app.state.store = store or TemplateStore()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/templates/validate", response_model=ValidationOut)
    def validate_template(body: TemplateIn) -> ValidationOut:
        v = validate(body.to_domain())
        return ValidationOut(valid=not v, violations=[ViolationOut(rule=x.rule, message=x.message) for x in v])

    @app.post("/templates", response_model=TemplateOut, status_code=201)
    def create_template(body: TemplateIn, store: Store) -> TemplateOut:
        t = body.to_domain()
        v = validate(t)
        if v:
            raise HTTPException(422, detail=[{"rule": x.rule, "message": x.message} for x in v])
        try:
            store.add(t)
        except DuplicateTemplate as e:
            raise HTTPException(409, detail=str(e)) from e
        return TemplateOut.of(t)

    @app.get("/templates", response_model=list[TemplateOut])
    def list_templates(store: Store, category: Category | None = None) -> list[TemplateOut]:
        return [TemplateOut.of(t) for t in store.list(category)]

    @app.get("/templates/{name}", response_model=TemplateOut)
    def get_template(name: str, store: Store, language: str = "en") -> TemplateOut:
        t = store.get(name, language)
        if not t:
            raise HTTPException(404, detail="template not found")
        return TemplateOut.of(t)

    @app.post("/templates/{name}/render", response_model=RenderOut)
    def render_template(name: str, body: RenderIn, store: Store) -> RenderOut:
        t = store.get(name, body.language)
        if not t:
            raise HTTPException(404, detail="template not found")
        try:
            return RenderOut(text=render(t, body.params))
        except RenderError as e:
            raise HTTPException(422, detail=str(e)) from e

    return app


app = create_app()
