from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema() -> None:
    statements = [
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS dias_exercicio INTEGER DEFAULT 1",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS mandato_parcial BOOLEAN DEFAULT FALSE",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS data_inicio_exercicio DATE",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS produtividade_diaria DOUBLE PRECISION DEFAULT 0",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS custo_diario DOUBLE PRECISION DEFAULT 0",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS z_produtividade DOUBLE PRECISION DEFAULT 0",
        "ALTER TABLE metricas_anuais ADD COLUMN IF NOT EXISTS z_custo DOUBLE PRECISION DEFAULT 0",
    ]
    with engine.begin() as conn:
        for sql in statements:
            conn.execute(text(sql))
