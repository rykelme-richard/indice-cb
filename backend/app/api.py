from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Autoria, Deputado, Despesa, EtlRun, MetricaAnual, Proposicao
from app.schemas import (
    DeputadoDetalhe,
    DeputadoResumo,
    DespesaCategoria,
    DespesaMensal,
    MetaResponse,
    ProposicaoItem,
    RankingItem,
    RankingResponse,
    ScatterPoint,
    StatsResponse,
)

router = APIRouter(prefix="/api")


def _latest_etl(db: Session, ano: int) -> EtlRun | None:
    return db.scalars(select(EtlRun).where(EtlRun.ano == ano).order_by(EtlRun.id.desc())).first()


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/meta", response_model=MetaResponse)
def meta(ano: int = Query(default=None), db: Session = Depends(get_db)):
    ano = ano or settings.ano
    run = _latest_etl(db, ano)
    n_deputados = db.scalar(select(func.count(MetricaAnual.id)).where(MetricaAnual.ano == ano)) or 0
    return MetaResponse(
        ano=ano,
        etl_status=run.status if run else "idle",
        etl_etapa=run.etapa if run else None,
        etl_mensagem=run.mensagem if run else "Aguardando primeira carga de dados",
        etl_started_at=run.started_at if run else None,
        etl_finished_at=run.finished_at if run else None,
        n_deputados=n_deputados,
        pesos={
            "proposicoes": settings.peso_proposicoes,
            "votos": settings.peso_votos,
            "discursos": settings.peso_discursos,
            "dias_flag_parcial": float(settings.dias_flag_parcial),
            "winsor_pct": settings.winsor_pct,
        },
    )


@router.get("/filtros")
def filtros(ano: int = Query(default=None), db: Session = Depends(get_db)):
    ano = ano or settings.ano
    partidos = db.scalars(
        select(Deputado.sigla_partido)
        .join(MetricaAnual)
        .where(MetricaAnual.ano == ano, Deputado.sigla_partido.is_not(None))
        .distinct()
        .order_by(Deputado.sigla_partido)
    ).all()
    ufs = db.scalars(
        select(Deputado.sigla_uf)
        .join(MetricaAnual)
        .where(MetricaAnual.ano == ano, Deputado.sigla_uf.is_not(None))
        .distinct()
        .order_by(Deputado.sigla_uf)
    ).all()
    return {"partidos": partidos, "ufs": ufs}


@router.get("/deputados")
def buscar_deputados(
    q: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    ano: int = Query(default=None),
    db: Session = Depends(get_db),
):
    ano = ano or settings.ano
    stmt = (
        select(Deputado, MetricaAnual)
        .join(MetricaAnual, MetricaAnual.deputado_id == Deputado.id)
        .where(MetricaAnual.ano == ano)
    )
    if q:
        stmt = stmt.where(Deputado.nome.ilike(f"%{q.strip()}%"))
    if uf:
        stmt = stmt.where(Deputado.sigla_uf == uf.upper())
    if partido:
        stmt = stmt.where(Deputado.sigla_partido == partido.upper())
    stmt = stmt.order_by(MetricaAnual.ranking.asc()).limit(50)
    rows = db.execute(stmt).all()
    return [
        {
            "id": d.id,
            "nome": d.nome,
            "sigla_partido": d.sigla_partido,
            "sigla_uf": d.sigla_uf,
            "url_foto": d.url_foto,
            "ranking": m.ranking,
        }
        for d, m in rows
    ]


def _ranking_query(db: Session, ano: int, uf: str | None, partido: str | None, q: str | None):
    stmt = (
        select(MetricaAnual, Deputado)
        .join(Deputado, Deputado.id == MetricaAnual.deputado_id)
        .where(MetricaAnual.ano == ano)
    )
    if uf:
        stmt = stmt.where(Deputado.sigla_uf == uf.upper())
    if partido:
        stmt = stmt.where(Deputado.sigla_partido == partido.upper())
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Deputado.nome.ilike(like))
    return stmt


@router.get("/ranking", response_model=RankingResponse)
def ranking(
    ano: int = Query(default=None),
    uf: str | None = None,
    partido: str | None = None,
    q: str | None = None,
    ordem: str = "ranking",
    dir: str = "asc",
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    ano = ano or settings.ano
    stmt = _ranking_query(db, ano, uf, partido, q)
    order_map = {
        "ranking": MetricaAnual.ranking,
        "indice": MetricaAnual.indice_cb,
        "custo": MetricaAnual.custo_total,
        "produtividade": MetricaAnual.produtividade,
        "proposicoes": MetricaAnual.n_proposicoes_proponente,
        "presencas": MetricaAnual.n_presencas,
        "votos": MetricaAnual.n_votos,
        "discursos": MetricaAnual.n_discursos,
        "nome": Deputado.nome,
        "score": MetricaAnual.score_0_100,
    }
    column = order_map.get(ordem, MetricaAnual.ranking)
    ordered = stmt.order_by(column.desc() if dir == "desc" else column.asc(), MetricaAnual.ranking.asc())
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(ordered.offset((page - 1) * per_page).limit(per_page)).all()
    itens = [
        RankingItem(
            ranking=m.ranking,
            deputado=DeputadoResumo.model_validate(d),
            custo_total=float(m.custo_total or 0),
            n_proposicoes=m.n_proposicoes,
            n_proposicoes_proponente=m.n_proposicoes_proponente,
            n_presencas=m.n_presencas,
            n_discursos=m.n_discursos,
            n_votos=m.n_votos,
            dias_exercicio=m.dias_exercicio or 1,
            mandato_parcial=bool(m.mandato_parcial),
            produtividade=m.produtividade,
            produtividade_diaria=m.produtividade_diaria,
            custo_diario=m.custo_diario,
            z_produtividade=m.z_produtividade,
            z_custo=m.z_custo,
            custo_norm=m.custo_norm,
            prod_norm=m.prod_norm,
            indice_cb=m.indice_cb,
            score_0_100=m.score_0_100,
        )
        for m, d in rows
    ]
    return RankingResponse(ano=ano, total=total, page=page, per_page=per_page, itens=itens)


@router.get("/scatter", response_model=list[ScatterPoint])
def scatter(
    ano: int = Query(default=None),
    uf: str | None = None,
    partido: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    ano = ano or settings.ano
    stmt = _ranking_query(db, ano, uf, partido, q).order_by(MetricaAnual.ranking.asc())
    rows = db.execute(stmt).all()
    return [
        ScatterPoint(
            id=d.id,
            nome=d.nome,
            sigla_partido=d.sigla_partido,
            sigla_uf=d.sigla_uf,
            custo_total=float(m.custo_total or 0),
            custo_30d=float(m.custo_diario or 0) * 30,
            produtividade=m.produtividade,
            indice_cb=m.indice_cb,
            score_0_100=m.score_0_100,
            ranking=m.ranking,
            mandato_parcial=bool(m.mandato_parcial),
        )
        for m, d in rows
    ]


@router.get("/stats", response_model=StatsResponse)
def stats(ano: int = Query(default=None), db: Session = Depends(get_db)):
    ano = ano or settings.ano
    n = db.scalar(select(func.count(MetricaAnual.id)).where(MetricaAnual.ano == ano)) or 0
    custo_total = float(db.scalar(select(func.coalesce(func.sum(MetricaAnual.custo_total), 0)).where(MetricaAnual.ano == ano)) or 0)
    indice_medio = float(db.scalar(select(func.coalesce(func.avg(MetricaAnual.indice_cb), 0)).where(MetricaAnual.ano == ano)) or 0)
    proposicoes_total = int(db.scalar(select(func.coalesce(func.sum(MetricaAnual.n_proposicoes_proponente), 0)).where(MetricaAnual.ano == ano)) or 0)
    presencas_total = int(db.scalar(select(func.coalesce(func.sum(MetricaAnual.n_presencas), 0)).where(MetricaAnual.ano == ano)) or 0)
    discursos_total = int(db.scalar(select(func.coalesce(func.sum(MetricaAnual.n_discursos), 0)).where(MetricaAnual.ano == ano)) or 0)

    partido_rows = db.execute(
        select(
            Deputado.sigla_partido,
            func.avg(MetricaAnual.indice_cb),
            func.sum(MetricaAnual.custo_total),
            func.count(MetricaAnual.id),
        )
        .join(Deputado, Deputado.id == MetricaAnual.deputado_id)
        .where(MetricaAnual.ano == ano, Deputado.sigla_partido.is_not(None))
        .group_by(Deputado.sigla_partido)
        .order_by(func.avg(MetricaAnual.indice_cb).desc())
        .limit(12)
    ).all()

    dispersao_rows = db.execute(
        select(MetricaAnual, Deputado)
        .join(Deputado, Deputado.id == MetricaAnual.deputado_id)
        .where(MetricaAnual.ano == ano)
        .order_by(MetricaAnual.ranking.asc())
    ).all()

    return StatsResponse(
        ano=ano,
        n_deputados=n,
        custo_total=custo_total,
        custo_medio=(custo_total / n) if n else 0,
        indice_medio=indice_medio,
        proposicoes_total=proposicoes_total,
        presencas_total=presencas_total,
        discursos_total=discursos_total,
        top_partidos=[
            {
                "partido": partido,
                "indice_medio": float(indice or 0),
                "custo_total": float(custo or 0),
                "n": int(qtd),
            }
            for partido, indice, custo, qtd in partido_rows
        ],
        dispersao=[
            {
                "id": d.id,
                "nome": d.nome,
                "partido": d.sigla_partido,
                "uf": d.sigla_uf,
                "custo": float(m.custo_total or 0),
                "produtividade": m.produtividade,
                "indice": m.indice_cb,
                "score": m.score_0_100,
            }
            for m, d in dispersao_rows
        ],
    )


@router.get("/deputados/{deputado_id}", response_model=DeputadoDetalhe)
def deputado_detalhe(deputado_id: int, ano: int = Query(default=None), db: Session = Depends(get_db)):
    ano = ano or settings.ano
    dep = db.get(Deputado, deputado_id)
    if not dep:
        raise HTTPException(status_code=404, detail="Deputado não encontrado")
    metrica = db.scalars(
        select(MetricaAnual).where(MetricaAnual.deputado_id == deputado_id, MetricaAnual.ano == ano)
    ).first()
    if not metrica:
        raise HTTPException(status_code=404, detail="Sem métricas para o ano informado")

    cat_rows = db.execute(
        select(Despesa.tipo, func.sum(Despesa.valor_liquido), func.count(Despesa.id))
        .where(Despesa.deputado_id == deputado_id, Despesa.ano == ano)
        .group_by(Despesa.tipo)
        .order_by(func.sum(Despesa.valor_liquido).desc())
    ).all()
    mes_rows = db.execute(
        select(Despesa.mes, func.sum(Despesa.valor_liquido))
        .where(Despesa.deputado_id == deputado_id, Despesa.ano == ano, Despesa.mes.is_not(None))
        .group_by(Despesa.mes)
        .order_by(Despesa.mes.asc())
    ).all()
    mes_map = {int(mes): float(valor or 0) for mes, valor in mes_rows}

    props = db.execute(
        select(Proposicao, Autoria)
        .join(Autoria, Autoria.proposicao_id == Proposicao.id)
        .where(Autoria.deputado_id == deputado_id, Autoria.ano == ano)
        .order_by(Proposicao.data_apresentacao.desc().nullslast())
        .limit(40)
    ).all()

    return DeputadoDetalhe(
        id=dep.id,
        nome=dep.nome,
        nome_civil=dep.nome_civil,
        sigla_partido=dep.sigla_partido,
        sigla_uf=dep.sigla_uf,
        url_foto=dep.url_foto,
        email=dep.email,
        situacao=dep.situacao,
        condicao_eleitoral=dep.condicao_eleitoral,
        sexo=dep.sexo,
        data_nascimento=dep.data_nascimento,
        municipio_nascimento=dep.municipio_nascimento,
        uf_nascimento=dep.uf_nascimento,
        escolaridade=dep.escolaridade,
        ano=ano,
        ranking=metrica.ranking,
        custo_total=float(metrica.custo_total or 0),
        n_despesas=metrica.n_despesas,
        n_proposicoes=metrica.n_proposicoes,
        n_proposicoes_proponente=metrica.n_proposicoes_proponente,
        n_presencas=metrica.n_presencas,
        n_discursos=metrica.n_discursos,
        n_votos=metrica.n_votos,
        n_votos_sim=metrica.n_votos_sim,
        n_votos_nao=metrica.n_votos_nao,
        n_votos_obstrucao=metrica.n_votos_obstrucao,
        n_votos_abstencao=metrica.n_votos_abstencao,
        dias_exercicio=metrica.dias_exercicio or 1,
        mandato_parcial=bool(metrica.mandato_parcial),
        data_inicio_exercicio=metrica.data_inicio_exercicio,
        produtividade=metrica.produtividade,
        produtividade_diaria=metrica.produtividade_diaria,
        custo_diario=metrica.custo_diario,
        z_produtividade=metrica.z_produtividade,
        z_custo=metrica.z_custo,
        custo_norm=metrica.custo_norm,
        prod_norm=metrica.prod_norm,
        indice_cb=metrica.indice_cb,
        score_0_100=metrica.score_0_100,
        despesas_por_categoria=[
            DespesaCategoria(tipo=tipo or "Outros", valor=float(valor or 0), quantidade=int(qtd))
            for tipo, valor, qtd in cat_rows
        ],
        despesas_por_mes=[DespesaMensal(mes=mes, valor=mes_map.get(mes, 0.0)) for mes in range(1, 13)],
        proposicoes=[
            ProposicaoItem(
                id=p.id,
                sigla_tipo=p.sigla_tipo,
                numero=p.numero,
                ano=p.ano,
                descricao_tipo=p.descricao_tipo,
                ementa=p.ementa,
                data_apresentacao=p.data_apresentacao,
                proponente=a.proponente,
            )
            for p, a in props
        ],
    )


@router.get("/comparar")
def comparar(
    a: int,
    b: int,
    ano: int = Query(default=None),
    db: Session = Depends(get_db),
):
    ano = ano or settings.ano

    def load(dep_id: int):
        dep = db.get(Deputado, dep_id)
        metrica = db.scalars(
            select(MetricaAnual).where(MetricaAnual.deputado_id == dep_id, MetricaAnual.ano == ano)
        ).first()
        if not dep or not metrica:
            raise HTTPException(status_code=404, detail=f"Deputado {dep_id} sem dados em {ano}")
        return {
            "id": dep.id,
            "nome": dep.nome,
            "sigla_partido": dep.sigla_partido,
            "sigla_uf": dep.sigla_uf,
            "url_foto": dep.url_foto,
            "ranking": metrica.ranking,
            "custo_total": float(metrica.custo_total or 0),
            "n_proposicoes_proponente": metrica.n_proposicoes_proponente,
            "n_presencas": metrica.n_presencas,
            "n_discursos": metrica.n_discursos,
            "n_votos": metrica.n_votos,
            "dias_exercicio": metrica.dias_exercicio or 1,
            "mandato_parcial": bool(metrica.mandato_parcial),
            "produtividade": metrica.produtividade,
            "indice_cb": metrica.indice_cb,
            "score_0_100": metrica.score_0_100,
        }

    return {"ano": ano, "a": load(a), "b": load(b)}
