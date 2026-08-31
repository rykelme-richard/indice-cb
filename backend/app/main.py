import logging
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.config import settings
from app.database import Base, SessionLocal, engine, ensure_schema
from app.etl.ingest import run_etl
from app.models import MetricaAnual
from sqlalchemy import func, select

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger(__name__)

app = FastAPI(
    title="Índice CB — Câmara dos Deputados",
    description="API do índice de custo-benefício parlamentar para 2026.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


def _maybe_start_etl() -> None:
    if not settings.etl_on_start:
        return
    db = SessionLocal()
    try:
        n = db.scalar(select(func.count(MetricaAnual.id)).where(MetricaAnual.ano == settings.ano)) or 0
        if n > 0:
            log.info("Métricas de %s já existem (%s deputados). ETL automático ignorado.", settings.ano, n)
            return
    finally:
        db.close()
    log.info("Base vazia — iniciando ETL de %s em segundo plano.", settings.ano)
    thread = threading.Thread(target=run_etl, kwargs={"ano": settings.ano}, daemon=True)
    thread.start()


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    _maybe_start_etl()
