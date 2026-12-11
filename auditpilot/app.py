import csv
import io
import re
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .config import Settings, FIXTURES, PROJECT_ROOT, initial_results, parse_targets_csv
from .store import Store, BusyError, TERMINAL
from .service import AuditService

RUN_ID = re.compile(r"run_[a-f0-9]{24}\Z")
SCREENSHOT = re.compile(r"(gated|early|broken)-(accept|reject)-(before|after)\.png\Z")


class CreateRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_ids: list[Literal["gated", "early", "broken"]] = Field(min_length=1, max_length=3)


class ImportCsv(BaseModel):
    model_config = ConfigDict(extra="forbid")
    csv: str = Field(max_length=32768)


class BodyLimitMiddleware:
    """Bound streamed writes before JSON parsing, including chunked requests."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}:
            return await self.app(scope, receive, send)
        chunks, size = [], 0
        while True:
            try:
                message = await asyncio.wait_for(receive(), timeout=5)
            except TimeoutError:
                return await JSONResponse({"detail": "Request body timed out."}, status_code=408)(scope, receive, send)
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > 65536:
                return await JSONResponse({"detail": "Request is larger than the local demo limit."}, status_code=413)(scope, receive, send)
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()
        await self.app(scope, replay, send)


def create_app(settings=None):
    settings = settings or Settings()
    store = Store(settings.data_dir / "runs.sqlite3")
    service = AuditService(settings, store)

    @asynccontextmanager
    async def lifespan(app):
        service.start()
        yield
        service.stop()

    app = FastAPI(title="Consent Observatory", version="1.2.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url="/api/openapi.json")
    app.state.store, app.state.service, app.state.settings = store, service, settings
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.add_middleware(BodyLimitMiddleware)

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        if request.method in {"POST", "PUT", "DELETE", "PATCH"}:
            origin = request.headers.get("origin")
            if origin and origin not in {settings.origin, settings.origin.replace("127.0.0.1", "localhost")}:
                return JSONResponse({"detail": "Only this local workspace origin may submit requests."}, status_code=403)
            length = request.headers.get("content-length")
            if length and (not length.isdigit() or int(length) > 65536):
                return JSONResponse({"detail": "Request is larger than the local demo limit."}, status_code=413)
        response = await call_next(request)
        script = "'self' 'unsafe-inline'" if request.url.path.startswith("/fixtures/") else "'self'"
        response.headers["Content-Security-Policy"] = f"default-src 'self'; script-src {script}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def safe_validation(request, error):
        return JSONResponse({"detail": "Request validation failed.", "errors": [{"field": ".".join(map(str, item["loc"])), "message": item["msg"]} for item in error.errors()]}, status_code=422)

    def run_or_404(run_id):
        if not RUN_ID.fullmatch(run_id):
            raise HTTPException(404, "Audit not found.")
        run = store.get(run_id)
        if not run:
            raise HTTPException(404, "Audit not found.")
        return run

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": "1.2.0", "mode": "controlled-local-demo"}

    @app.get("/api/catalog")
    def catalog():
        return {"targets": settings.catalog(), "mode": "controlled-local-demo", "origin": settings.origin}

    @app.get("/api/demo.csv")
    def demo_csv():
        output = io.StringIO(newline="")
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["url"])
        writer.writerows([[row["url"]] for row in settings.catalog()])
        return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="consent-observatory-targets.csv"'})

    @app.post("/api/import")
    def import_csv(body: ImportCsv):
        try:
            return parse_targets_csv(body.csv, settings)
        except ValueError as error:
            raise HTTPException(400, str(error)) from None

    @app.get("/api/runs")
    def runs():
        return {"runs": store.list()}

    @app.post("/api/runs", status_code=201)
    def create_run(body: CreateRun):
        if len(set(body.target_ids)) != len(body.target_ids):
            raise HTTPException(400, "Choose each fixture once.")
        try:
            run = store.create(body.target_ids, initial_results(body.target_ids, settings))
        except BusyError as error:
            raise HTTPException(409, str(error)) from None
        service.enqueue(run["id"])
        return run

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str):
        return run_or_404(run_id)

    @app.post("/api/runs/{run_id}/cancel")
    def cancel(run_id: str):
        run_or_404(run_id)
        run = store.request_cancel(run_id)
        if run is None:
            raise HTTPException(409, "This audit has already finished.")
        if run["status"] == "cancelled":
            service.report(run_id)
        return store.get(run_id)

    @app.get("/api/runs/{run_id}/files/{filename}")
    def evidence(run_id: str, filename: str):
        run = run_or_404(run_id)
        is_report = filename in {"report.html", "report.csv", "results.json"}
        if not is_report and not SCREENSHOT.fullmatch(filename):
            raise HTTPException(404, "Evidence file not found.")
        if is_report and not run["reports_ready"]:
            raise HTTPException(409, "Exports are not ready yet.")
        directory = (settings.data_dir / "runs" / run_id).resolve()
        path = (directory / filename).resolve()
        if path.parent != directory or not path.is_file():
            raise HTTPException(404, "Evidence file not found.")
        types = {".png": "image/png", ".csv": "text/csv", ".html": "text/html", ".json": "application/json"}
        return FileResponse(path, media_type=types[path.suffix], filename=f"Consent Observatory-{run_id}-{filename}" if is_report else None)

    @app.get("/fixtures/{fixture_id}", response_class=HTMLResponse)
    def fixture(fixture_id: str):
        if fixture_id not in FIXTURES:
            raise HTTPException(404, "Fixture not found.")
        template = (Path(__file__).parent / "fixtures/site.html").read_text()
        return HTMLResponse(template.replace("{{BEHAVIOR}}", fixture_id))

    @app.get("/signals/collect")
    def synthetic_signal():
        return Response(status_code=204)

    web = PROJECT_ROOT / "frontend/dist"
    if (web / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")

    @app.get("/", response_class=HTMLResponse)
    def index():
        if not (web / "index.html").is_file():
            return HTMLResponse("<h1>Consent Observatory frontend is not built</h1><p>Run npm ci --prefix frontend and npm run build --prefix frontend.</p>", status_code=503)
        return FileResponse(web / "index.html")

    return app
