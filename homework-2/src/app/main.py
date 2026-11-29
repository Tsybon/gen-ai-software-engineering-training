"""FastAPI app: ticket CRUD, bulk import, auto-classification, static UI."""
import logging
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from . import importers
from .classifier import classify
from .models import (
    Category, Classification, Priority, Status, Ticket, TicketCreate, TicketUpdate, now_utc,
)
from .store import TicketStore

logger = logging.getLogger("support.api")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
CLOSED_STATUSES = {Status.RESOLVED, Status.CLOSED}
STATIC_DIR = Path(__file__).parent / "static"


def _error(code: int, message: str, details: list[Any] | None = None) -> JSONResponse:
    return JSONResponse(status_code=code, content={"error": message, "details": details or []})


def _validation_details(errors: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
        for e in errors
    ]


def _apply_classification(ticket: Ticket) -> Ticket:
    result = classify(ticket.subject, ticket.description)
    return ticket.model_copy(update={
        "category": result.category,
        "priority": result.priority,
        "classification": result,
        "updated_at": now_utc(),
    })


def _resolved_at(old: Ticket, new_status: Status) -> Any:
    if new_status in CLOSED_STATUSES:
        return old.resolved_at or now_utc()
    return None


def create_app() -> FastAPI:
    app = FastAPI(title="Intelligent Customer Support API", version="1.0.0")
    store = TicketStore()
    app.state.store = store

    @app.exception_handler(RequestValidationError)
    async def on_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _error(400, "Validation failed", _validation_details(exc.errors()))

    @app.exception_handler(HTTPException)
    async def on_http(_: Request, exc: HTTPException) -> JSONResponse:
        return _error(exc.status_code, str(exc.detail))

    def get_or_404(ticket_id: UUID) -> Ticket:
        ticket = store.get(ticket_id)
        if ticket is None:
            raise HTTPException(404, f"Ticket {ticket_id} not found")
        return ticket

    @app.post("/tickets", status_code=201, response_model=Ticket)
    def create_ticket(data: TicketCreate, auto_classify: bool = False) -> Ticket:
        ticket = Ticket(**data.model_dump())
        if auto_classify:
            ticket = _apply_classification(ticket)
        logger.info("created ticket %s", ticket.id)
        return store.save(ticket)

    @app.post("/tickets/import")
    async def import_tickets(
        file: UploadFile = File(...), auto_classify: bool = False
    ) -> JSONResponse:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            return _error(413, f"File larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
        try:
            fmt = importers.detect_format(file.filename, file.content_type)
            records = importers.parse(content, fmt)
        except importers.ImportFormatError as exc:
            return _error(400, str(exc))

        created: list[Ticket] = []
        failed: list[dict[str, Any]] = []
        for index, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                failed.append({"record": index,
                               "errors": [{"field": "", "message": "Record must be an object"}]})
                continue
            try:
                ticket = Ticket(**TicketCreate.model_validate(record).model_dump())
            except ValidationError as exc:
                failed.append({"record": index, "errors": _validation_details(exc.errors())})
                continue
            if auto_classify:
                ticket = _apply_classification(ticket)
            created.append(store.save(ticket))

        summary = {
            "format": fmt,
            "total": len(records),
            "successful": len(created),
            "failed": len(failed),
            "errors": failed,
            "created_ids": [str(t.id) for t in created],
        }
        logger.info("import %s: %d ok, %d failed", fmt, len(created), len(failed))
        return JSONResponse(status_code=201 if created else 400, content=summary)

    @app.get("/tickets", response_model=list[Ticket])
    def list_tickets(
        category: Category | None = None,
        priority: Priority | None = None,
        status_: Status | None = Query(None, alias="status"),
        assigned_to: str | None = None,
        customer_id: str | None = None,
        tag: str | None = None,
    ) -> list[Ticket]:
        filters = {
            "category": category, "priority": priority, "status": status_,
            "assigned_to": assigned_to, "customer_id": customer_id,
        }
        result = [
            t for t in store.all()
            if all(v is None or getattr(t, k) == v for k, v in filters.items())
            and (tag is None or tag in t.tags)
        ]
        return sorted(result, key=lambda t: t.created_at, reverse=True)

    @app.get("/tickets/{ticket_id}", response_model=Ticket)
    def get_ticket(ticket_id: UUID) -> Ticket:
        return get_or_404(ticket_id)

    @app.put("/tickets/{ticket_id}", response_model=Ticket)
    def update_ticket(ticket_id: UUID, data: TicketUpdate) -> Ticket:
        old = get_or_404(ticket_id)
        changes = data.model_dump(exclude_unset=True)
        nulls = [k for k, v in changes.items() if v is None and k != "assigned_to"]
        if nulls:
            raise HTTPException(400, f"Fields cannot be null: {', '.join(nulls)}")
        if "status" in changes:
            changes["resolved_at"] = _resolved_at(old, changes["status"])
        overridden = {k for k in ("category", "priority") if changes.get(k) is not None}
        if overridden and old.classification:
            changes["classification"] = old.classification.model_copy(
                update={"manual_override": True}
            )
            logger.info("manual override on %s: %s", ticket_id, {k: changes[k] for k in overridden})
        merged = old.model_dump() | changes | {"updated_at": now_utc()}
        return store.save(Ticket.model_validate(merged))

    @app.delete("/tickets/{ticket_id}", status_code=204)
    def delete_ticket(ticket_id: UUID) -> Response:
        get_or_404(ticket_id)
        store.delete(ticket_id)
        return Response(status_code=204)

    @app.post("/tickets/{ticket_id}/auto-classify", response_model=Classification)
    def auto_classify_ticket(ticket_id: UUID) -> Classification:
        ticket = _apply_classification(get_or_404(ticket_id))
        store.save(ticket)
        logger.info("auto-classified %s", ticket_id)
        return ticket.classification

    if STATIC_DIR.exists():
        app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="ui")
    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
app = create_app()
