from __future__ import annotations

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import MetricaAnual


def _zscore(values: np.ndarray) -> np.ndarray:
    std = float(values.std(ddof=0))
    if std < 1e-12:
        return np.zeros_like(values)
    return (values - values.mean()) / std


def _minmax(values: np.ndarray) -> np.ndarray:
    lo = float(values.min())
    hi = float(values.max())
    if hi - lo < 1e-12:
        return np.full_like(values, 50.0, dtype=float)
    return (values - lo) / (hi - lo) * 100.0


def _winsor(values: np.ndarray, pct: float) -> np.ndarray:
    if len(values) < 20:
        return values.copy()
    lo, hi = np.quantile(values, [pct, 1.0 - pct])
    return np.clip(values, lo, hi)


def compute_index(db: Session, ano: int) -> None:
    rows = list(db.scalars(select(MetricaAnual).where(MetricaAnual.ano == ano)).all())
    if not rows:
        return

    janela = float(settings.janela_dias)
    prod_30 = np.array([float(r.produtividade_diaria or 0) * janela for r in rows], dtype=float)
    custo_30 = np.array([float(r.custo_diario or 0) * janela for r in rows], dtype=float)
    custo_log = np.log1p(np.clip(custo_30, 0, None))

    # Capa outliers nas entradas — senão CEAP=0 vira z_custo ≈ −8 e domina o índice.
    z_p = _zscore(_winsor(prod_30, settings.winsor_pct))
    z_c = _zscore(_winsor(custo_log, settings.winsor_pct))
    indice = z_p - z_c
    score = _minmax(_winsor(indice, settings.winsor_pct))

    ranked = sorted(
        enumerate(rows),
        key=lambda item: (-float(indice[item[0]]), item[1].custo_total, item[1].deputado_id),
    )
    order = {idx: position for position, (idx, _) in enumerate(ranked, start=1)}

    for i, row in enumerate(rows):
        row.produtividade = float(prod_30[i])
        row.prod_norm = float(z_p[i])
        row.custo_norm = float(z_c[i])
        row.z_produtividade = float(z_p[i])
        row.z_custo = float(z_c[i])
        row.indice_cb = float(indice[i])
        row.score_0_100 = round(float(score[i]), 2)
        row.ranking = order[i]
    db.commit()
