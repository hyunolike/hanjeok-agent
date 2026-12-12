"""The guide's HTTP surface. Contract: `specs/002-hanjeok-guide-agent/contracts/guide-api.md`.

Read-only towards Hanjeok and the wiki. Refresh and evaluation are not here:
they rebuild the graph or spend model quota, and this demo has no
authentication to put in front of that. They are `guide` commands instead.

No response carries a stack trace or a provider's message. A failure is one of
a fixed list of causes with a sentence written for the visitor.
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from threading import Lock
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from guide.admission import Admission, ManagedStream, complete_in_thread
from guide.agent import Agent
from guide.eval.store import ReportStore
from guide.live import LiveClient, Recording
from guide.model import Model
from guide.sources import Places, Policy
from guide.visits import VisitCapacity, Visits

log = logging.getLogger("guide")

STRATEGIES = ("graph", "vector")
TERMINAL = ("done", "ask_user", "stopped")
INTERNAL_MESSAGE = "안내 서버에서 문제가 생겨 답하지 못했습니다. 잠시 뒤에 다시 물어봐 주세요."


@dataclass(frozen=True, slots=True)
class Snapshot:
    """The copy of the data one request reads, from start to finish."""

    places: Places
    generation: str
    exported_at: str
    wiki_as_of: str
    counts: dict[str, int]


class Runtime(Protocol):
    visits: Visits
    checkpointer: Any
    callbacks: list
    live: LiveClient
    model: Model
    policy: Policy

    def snapshot(self) -> Snapshot | None:
        """`None` when there is no active generation or the graph cannot be reached."""


def _error(status: int, cause: str, **extra: Any) -> JSONResponse:
    headers = {"Retry-After": str(extra["retry_after_s"])} if "retry_after_s" in extra else None
    return JSONResponse({"cause": cause, **extra}, status_code=status, headers=headers)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _address(request: Request) -> str:
    # Behind a proxy every visitor would share the proxy's address. The header
    # is trusted only when the deployment says a proxy it controls sets it.
    if os.environ.get("GUIDE_TRUST_PROXY") == "1":
        if os.environ.get("GUIDE_CLIENT_IP_HEADER") == "cf-connecting-ip":
            from ipaddress import ip_address

            try:
                return str(ip_address(request.headers.get("cf-connecting-ip", "")))
            except ValueError:
                return request.client.host if request.client else "unknown"
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


def _place_hit(place) -> dict:
    return {
        "place_id": place.id,
        "name": place.name,
        "region": place.region_label or "",
        "has_congestion_data": place.has_congestion_data,
    }


def allowed_origins() -> list[str]:
    configured = [
        o.strip() for o in os.environ.get("GUIDE_CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()
    ]
    if configured:
        return configured
    if os.environ.get("GUIDE_ENV") == "production":
        # A default here would be either too open or silently wrong.
        raise RuntimeError("GUIDE_CORS_ALLOWED_ORIGINS is required in production")
    return ["http://localhost:3000"]


def create_app(
    runtime: Runtime | None = None,
    *,
    origins: list[str] | None = None,
    reports: ReportStore | None = None,
    max_concurrent: int | None = None,
) -> FastAPI:
    research_runtime = os.environ.get('GUIDE_RESEARCH_RUNTIME', 'deepagents')
    if research_runtime not in ('deepagents', 'langgraph'):
        raise ValueError('GUIDE_RESEARCH_RUNTIME must be deepagents or langgraph')
    state: dict[str, Any] = {"runtime": runtime}
    reports = reports or ReportStore()
    admission = Admission(
        max_concurrent if max_concurrent is not None
        else int(os.environ.get("GUIDE_MAX_CONCURRENT", "2"))
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        owned = state["runtime"] is None
        if owned:
            state["runtime"] = EnvRuntime()
        try:
            yield
        finally:
            if owned:
                state["runtime"].close()

    app = FastAPI(
        title="Hanjeok guide", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins if origins is not None else allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["content-type", "accept"],
    )

    def ready() -> tuple[Runtime, Snapshot | None]:
        current: Runtime = state["runtime"]
        try:
            return current, current.snapshot()
        except Exception:
            log.exception("graph unreachable")
            return current, None

    @app.post("/internal/region-brief")
    async def region_brief(request: Request):
        from pydantic import ValidationError

        from guide.region_brief import RegionBriefRequest, summarize

        secret = os.environ.get("GUIDE_INTERNAL_SECRET", "")
        supplied = request.headers.get("authorization", "")
        if not secret or not hmac.compare_digest(supplied.encode(), ("Bearer " + secret).encode()):
            return _error(401, "unauthorized")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > 32768:
                return _error(413, "invalid_request")
            raw.extend(chunk)
        today = datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
        try:
            body = RegionBriefRequest.model_validate_json(raw)
            body.check(today)
        except (ValidationError, ValueError):
            return _error(400, "invalid_request")
        lease = admission.acquire(f"region:{today}:{body.regionCode}")
        if lease is None:
            return _error(429, "busy", retry_after_s=60)
        try:
            return await complete_in_thread(summarize, state["runtime"].model, body)
        except Exception:
            # Never return provider text, source text, secrets or tracebacks.
            return _error(503, "region_brief_unavailable")
        finally:
            lease.release()

    @app.post("/guide/ask")
    async def ask(request: Request):
        try:
            body = await request.json()
        except ValueError:
            return _error(400, "invalid_request", detail="body is not JSON")
        if not isinstance(body, dict):
            return _error(400, "invalid_request", detail="body is not an object")
        question = body.get("question")
        question = question.strip() if isinstance(question, str) else ""
        if not 1 <= len(question) <= 500:
            return _error(400, "invalid_request", detail="question must be 1 to 500 characters")
        strategy = body.get("strategy") or "graph"
        if strategy not in STRATEGIES:
            return _error(400, "invalid_request", detail="strategy must be graph or vector")
        visit_id = body.get("visit_id")
        if visit_id is not None and not isinstance(visit_id, str):
            return _error(400, "invalid_request", detail="visit_id must be a string or null")
        choice = body.get("choice")
        if choice is not None and (not isinstance(choice, int) or isinstance(choice, bool)):
            return _error(400, "invalid_request", detail="choice must be a place id or null")
        # What the calling screen already knows. Hanjeok's place page sends the
        # place and day on it, so the agent need not find them in the words.
        context = body.get("context") or {}
        if not isinstance(context, dict) or set(context) - {"place_id", "date"}:
            return _error(400, "invalid_request", detail="context may hold place_id and date only")
        place_id = context.get("place_id")
        if place_id is not None and (not isinstance(place_id, int) or isinstance(place_id, bool)):
            return _error(400, "invalid_request", detail="context.place_id must be a place id")
        if context.get("date") is not None:
            try:
                date.fromisoformat(context["date"])
            except (TypeError, ValueError):
                return _error(400, "invalid_request", detail="context.date must be YYYY-MM-DD")

        current = state["runtime"]
        visits = current.visits
        try:
            visit, created = visits.open_provisional(visit_id)
        except VisitCapacity:
            return _error(429, "usage_limit", scope="day", retry_after_s=30)
        delivered = False

        def release_visit():
            visits.unpin(visit)
            if created and not delivered:
                visits.discard(visit)

        lease = admission.acquire(visit, on_release=release_visit)
        if lease is None:
            if created:
                visits.discard(visit)
            return _error(429, "usage_limit", scope="visitor", retry_after_s=5)
        visits.pin(visit)
        handed_off = False
        try:
            current, snapshot = await complete_in_thread(ready)
            if snapshot is None:
                return _error(503, "not_ready", detail="no compatible data is loaded")

            def agent() -> Agent:
                return Agent(
                    current.model,
                    snapshot.places,
                    current.policy,
                    current.live,
                    strategy=strategy,
                    checkpointer=current.checkpointer,
                    callbacks=current.callbacks,
                    research_runtime=research_runtime,
                )

            if choice is not None:
                offered = agent().pending(visit) or []
                if choice not in [candidate["place_id"] for candidate in offered]:
                    return _error(
                        400, "invalid_request", detail="choice is not one of the offered candidates"
                    )
            limit = visits.admit(visit, _address(request))
            if limit is not None:
                return _error(
                    429, "usage_limit", scope=limit.scope, retry_after_s=limit.retry_after_s
                )

            def stream() -> Iterator[str]:
                nonlocal delivered
                yield _sse(
                    "visit",
                    {
                        "visit_id": visit,
                        "as_of": {"export": snapshot.exported_at, "wiki": snapshot.wiki_as_of},
                    },
                )
                delivered = True
                ended = False
                events = agent().stream(question, thread_id=visit, resume=choice, context=context)
                try:
                    for name, data in events:
                        if ended:
                            continue
                        ended = name in TERMINAL
                        yield _sse(name, data)
                except Exception:
                    log.exception("question failed")
                finally:
                    events.close()
                if not ended:
                    yield _sse(
                        "stopped",
                        {"outcome": "failed", "cause": "service_unreachable",
                         "message": INTERNAL_MESSAGE},
                    )

            response = ManagedStream(
                stream(), lease, media_type="text/event-stream",
                headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
            )
            handed_off = True
            return response
        finally:
            if not handed_off:
                lease.release()

    @app.get("/guide/places")
    def places(query: str = ""):
        query = query.strip()
        if not 1 <= len(query) <= 50:
            return _error(400, "invalid_request", detail="query must be 1 to 50 characters")
        _, snapshot = ready()
        if snapshot is None:
            return _error(503, "not_ready", detail="no data is loaded")
        found = snapshot.places.match_name(query)
        return {"places": [_place_hit(place) for place in found], "as_of": snapshot.exported_at}

    @app.get("/guide/places/{place_id}")
    def place(place_id: int):
        _, snapshot = ready()
        if snapshot is None:
            return _error(503, "not_ready", detail="no data is loaded")
        found = snapshot.places.detail(place_id)
        if found is None:
            return _error(404, "unknown_place")
        category = " ".join(part for part in (found.category_mid, found.category_small) if part)
        return {
            # No congestion value: it is date-bound and only a question fetches it.
            "place": {
                **_place_hit(found),
                "category": category or None,
                "overview": found.overview or found.summary,
            },
            "related": [
                {
                    "place_id": row.place.id,
                    "name": row.place.name,
                    "region": row.place.region_label or "",
                    # Position in Hanjeok's order, so an unranked link still has a place in it.
                    "rank": position,
                }
                for position, row in enumerate(snapshot.places.related(place_id, limit=10), start=1)
            ],
            "events": [
                {
                    "id": event.id,
                    "name": event.name,
                    "start_date": event.start_date,
                    "end_date": event.end_date,
                }
                for event in snapshot.places.events(place_id, on=None)
            ],
            "as_of": snapshot.exported_at,
        }

    @app.get("/guide/status")
    def status():
        current, snapshot = ready()
        limits = {"per_visitor": current.visits.per_visitor, "per_day": current.visits.per_day}
        if snapshot is None:
            return {
                "ready": False,
                "as_of": {"export": None, "wiki": None},
                "counts": {"places": 0, "related": 0, "events": 0, "regions": 0},
                "generation": None,
                "limits": limits,
            }
        return {
            "ready": True,
            "as_of": {"export": snapshot.exported_at, "wiki": snapshot.wiki_as_of or None},
            "counts": snapshot.counts,
            "generation": snapshot.generation,
            "limits": limits,
        }

    @app.get("/guide/ready")
    def readiness():
        _, snapshot = ready()
        if snapshot is None:
            return _error(503, "not_ready")
        return {"ready": True}

    # Reports are files written by `guide eval`. Reading them needs neither the
    # graph nor a model, so the page works while the rest is starting or down.
    @app.get("/guide/eval/latest")
    def eval_latest():
        return reports.latest() or _error(404, "no_report")

    @app.get("/guide/eval/{report_id}")
    def eval_report(report_id: str):
        return reports.get(report_id) or _error(404, "no_report")

    @app.get("/guide/eval/{report_id}/samples/{question_id}")
    def eval_sample(report_id: str, question_id: str):
        return reports.sample(report_id, question_id) or _error(404, "no_sample")

    return app


def checkpointer_from_env(*, reset: bool = False):
    """Checkpoint storage; persisting it alone does not persist the Visits registry.

    The lean API resets unreachable threads on process startup. Other callers
    may retain the file by leaving reset off.
    """
    path = os.environ.get("GUIDE_CHECKPOINT_DB")
    if not path:
        from langgraph.checkpoint.memory import InMemorySaver

        return InMemorySaver()
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    saver = SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    saver.setup()
    if reset:
        # The API's Visits registry is process-local; prior process threads
        # have no reachable visit and must not accumulate on disk forever.
        with saver.conn:
            saver.conn.execute("DELETE FROM writes")
            saver.conn.execute("DELETE FROM checkpoints")
        saver.conn.execute("VACUUM")
    return saver


def tracing_callbacks() -> list:
    """Langfuse, when its keys are set; nothing otherwise.

    A trace holds the question, every prompt and every reply, and it leaves
    this machine for whichever Langfuse the keys point at. So it is off unless
    someone turned it on, and a deployment that turns it on should say so to
    its visitors.
    """
    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        return []
    from langfuse.langchain import CallbackHandler

    return [CallbackHandler()]


class EnvRuntime:
    """The real wiring: local Neo4j, the local embedding model, NVIDIA, Hanjeok.

    Nothing heavy happens here. The embedding model loads on the first search
    and the chat client on the first question, so the status endpoint answers
    as soon as the process is up.
    """

    def __init__(self) -> None:
        from bench.graph.store import driver_from_env
        from guide.embeddings import embedder_from_env
        from guide.model import GuideModel
        from guide.sources import GraphPolicy

        self._store_kind = os.environ.get("GUIDE_STORE", "neo4j")
        if self._store_kind not in ("neo4j", "sqlite"):
            raise ValueError("GUIDE_STORE must be neo4j or sqlite")
        self._driver = driver_from_env() if self._store_kind == "neo4j" else None
        self._embedder = embedder_from_env()
        self._gazetteers: dict[str, dict] = {}
        self._snapshot_lock = Lock()
        self.model = GuideModel()
        self._sqlite = None
        if self._store_kind == "sqlite":
            from guide.sqlite_store import SQLiteStore

            try:
                self._sqlite = SQLiteStore(
                    os.environ["GUIDE_SNAPSHOT_DB"], os.environ["GUIDE_SNAPSHOT_MANIFEST"],
                    self._embedder,
                )
            except (KeyError, ValueError, OSError, sqlite3.Error):
                log.warning("SQLite snapshot unavailable; readiness stays false")
            self.policy = self._sqlite.policy if self._sqlite else None
        else:
            self.policy = GraphPolicy(self._driver, self._embedder)
        self.checkpointer = checkpointer_from_env(
            reset=os.environ.get("GUIDE_RESET_CHECKPOINTS") == "1"
        )
        self.callbacks = tracing_callbacks()
        self.visits = Visits(
            per_visitor=int(os.environ.get("GUIDE_LIMIT_PER_VISITOR", "20")),
            per_day=int(os.environ.get("GUIDE_LIMIT_PER_DAY", "400")),
            on_expire=self.checkpointer.delete_thread,
            max_visits=int(os.environ.get("GUIDE_MAX_VISITS", "128")),
        )
        mode = os.environ.get("GUIDE_LIVE_MODE", "live")
        directory = os.environ.get("GUIDE_LIVE_RECORDING") or (
            str(Path("tests") / "fixtures" / "hanjeok-live") if mode == "replay" else ""
        )
        self.live = LiveClient(
            mode=mode,
            base_url=os.environ.get("HANJEOK_BASE_URL", ""),
            recording=Recording(directory) if directory else None,
        )

    def snapshot(self) -> Snapshot | None:
        with self._snapshot_lock:
            return self._snapshot()

    def _snapshot(self) -> Snapshot | None:
        if getattr(self, "_store_kind", "neo4j") == "sqlite":
            if self._sqlite is None:
                return None
            meta = self._sqlite.meta
            return Snapshot(
                self._sqlite.places, meta["generation"], meta["exported_at"],
                meta.get("wiki_as_of", ""), meta["counts"],
            )
        from bench.graph.store import session
        from guide.embeddings import compatible
        from guide.graph import read
        from guide.sources import WIKI_CORPUS, GraphPlaces, group_gazetteer

        active = read.active(self._driver)
        if active is None:
            return None
        with session(self._driver) as s:
            row = s.run(
                "MATCH (c:Corpus {name: $name}) RETURN c.loaded_at AS at, "
                "c.embedding_model AS embedding_model", name=WIKI_CORPUS
            ).single()
        if not compatible(
            self._embedder, active.embedding_model, row["embedding_model"] if row else None
        ):
            return None
        if active.generation not in self._gazetteers:
            self._gazetteers = {
                active.generation: group_gazetteer(read.gazetteer(self._driver, active.generation))
            }
        return Snapshot(
            GraphPlaces(self._driver, active, self._embedder, self._gazetteers[active.generation]),
            active.generation,
            active.exported_at,
            (row["at"] if row else "") or "",
            active.counts,
        )

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()
        if self._sqlite is not None:
            self._sqlite.close()
        close = getattr(self._embedder, "close", None)
        if close:
            close()
        conn = getattr(self.checkpointer, "conn", None)
        if conn is not None:
            conn.close()


def __getattr__(name: str):
    # `uvicorn guide.api:app` builds the app on first access, so importing this
    # module in a test does not read the environment or open a connection.
    if name == "app":
        return create_app()
    raise AttributeError(name)
