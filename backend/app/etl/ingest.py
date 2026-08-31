from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime

import pandas as pd
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session
from unidecode import unidecode

from app.config import settings
from app.database import SessionLocal
from app.etl.camara import CamaraClient, normalize_name
from app.etl.index import compute_index
from app.models import Autoria, Deputado, Despesa, EtlRun, MetricaAnual, Proposicao

log = logging.getLogger(__name__)


def _to_int(value) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return None
    try:
        return int(float(text.replace(",", ".")))
    except ValueError:
        return None


def _to_float(value) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return 0.0
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return 0.0
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return 0.0


def _parse_date(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()[:10]
    if not text or text.lower() in {"nan", "none"}:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _parse_datetime(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    return None


def _set_etapa(db: Session, run: EtlRun, etapa: str, mensagem: str | None = None) -> None:
    run.etapa = etapa
    run.mensagem = mensagem
    db.commit()
    log.info("%s — %s", etapa, mensagem or "")


def periodo_exercicio(data_status: date | None, ano: int, hoje: date | None = None) -> tuple[date, int, bool]:
    inicio_ano = date(ano, 1, 1)
    fim = min(date(ano, 12, 31), hoje or date.today())
    inicio = inicio_ano
    if data_status and data_status > inicio_ano:
        inicio = min(data_status, fim)
    dias = max((fim - inicio).days + 1, 1)
    parcial = inicio > date(ano, 1, 31) or dias < settings.dias_flag_parcial
    return inicio, dias, parcial


def ingest_mandatos(
    db: Session,
    ano: int,
    deputado_ids: set[int],
    run: EtlRun,
) -> dict[int, dict]:
    ordered = sorted(deputado_ids)
    result: dict[int, dict] = {}
    done = 0

    def fetch(dep_id: int) -> tuple[int, dict]:
        local = CamaraClient()
        try:
            detalhe = local.deputado_detalhe(dep_id)
        except Exception as exc:  # noqa: BLE001
            log.warning("Mandato indisponível para %s: %s", dep_id, exc)
            detalhe = {}
        status = detalhe.get("ultimoStatus") or {}
        data_status = _parse_date(status.get("data"))
        inicio, dias, parcial = periodo_exercicio(data_status, ano)
        return dep_id, {
            "inicio": inicio,
            "dias": dias,
            "parcial": parcial,
            "situacao": status.get("situacao"),
            "condicao": status.get("condicaoEleitoral"),
            "nome_civil": detalhe.get("nomeCivil"),
        }

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(fetch, dep_id) for dep_id in ordered]
        for future in as_completed(futures):
            dep_id, info = future.result()
            result[dep_id] = info
            dep = db.get(Deputado, dep_id)
            if dep:
                if info.get("situacao"):
                    dep.situacao = info["situacao"]
                if info.get("condicao"):
                    dep.condicao_eleitoral = info["condicao"]
                if info.get("nome_civil"):
                    dep.nome_civil = info["nome_civil"]
            done += 1
            if done % 40 == 0:
                _set_etapa(db, run, "mandatos", f"{done}/{len(ordered)} deputados")
    db.commit()
    return result


def ingest_deputados(db: Session, client: CamaraClient, legislatura: int = 57) -> set[int]:
    rows = client.deputados_legislatura(legislatura)
    unique: dict[int, dict] = {}
    for item in rows:
        unique[int(item["id"])] = item
    ids: set[int] = set()
    for dep_id, item in unique.items():
        ids.add(dep_id)
        existing = db.get(Deputado, dep_id)
        payload = dict(
            nome=item.get("nome") or "",
            nome_normalizado=normalize_name(item.get("nome")),
            sigla_partido=item.get("siglaPartido"),
            sigla_uf=item.get("siglaUf"),
            url_foto=item.get("urlFoto"),
            email=item.get("email"),
            id_legislatura=item.get("idLegislatura") or legislatura,
        )
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(Deputado(id=dep_id, **payload))
    db.commit()
    return ids


def ingest_despesas(db: Session, client: CamaraClient, ano: int, deputado_ids: set[int]) -> set[int]:
    df = client.load_ceap(ano)
    df["deputado_id"] = df["ideCadastro"].map(_to_int)
    df["ano"] = df["numAno"].map(_to_int)
    df = df[df["ano"] == ano].dropna(subset=["deputado_id"])
    missing = {int(x) for x in df["deputado_id"].unique()} - deputado_ids
    for dep_id in missing:
        sample = df[df["deputado_id"] == dep_id].iloc[0]
        db.add(
            Deputado(
                id=dep_id,
                nome=str(sample.txNomeParlamentar) if pd.notna(sample.txNomeParlamentar) else f"Deputado {dep_id}",
                nome_normalizado=normalize_name(sample.txNomeParlamentar),
                sigla_partido=sample.sgPartido if pd.notna(sample.sgPartido) else None,
                sigla_uf=sample.sgUF if pd.notna(sample.sgUF) else None,
                id_legislatura=_to_int(sample.codLegislatura),
            )
        )
        deputado_ids.add(dep_id)
    if missing:
        db.commit()
    db.execute(delete(Despesa).where(Despesa.ano == ano))
    db.commit()

    records = []
    for row in df.itertuples(index=False):
        records.append(
            Despesa(
                deputado_id=int(row.deputado_id),
                ano=ano,
                mes=_to_int(row.numMes),
                tipo=(str(row.txtDescricao).strip() if pd.notna(row.txtDescricao) else None),
                fornecedor=(str(row.txtFornecedor).strip()[:300] if pd.notna(row.txtFornecedor) else None),
                cnpj_cpf=(str(row.txtCNPJCPF).strip() if pd.notna(row.txtCNPJCPF) else None),
                valor_liquido=_to_float(row.vlrLiquido),
                valor_documento=_to_float(row.vlrDocumento),
                data_emissao=_parse_date(row.datEmissao),
                url_documento=(str(row.urlDocumento).strip() if pd.notna(row.urlDocumento) else None),
                ide_documento=(str(row.ideDocumento).strip() if pd.notna(row.ideDocumento) else None),
            )
        )
        if len(records) >= 2000:
            db.bulk_save_objects(records)
            db.commit()
            records.clear()
    if records:
        db.bulk_save_objects(records)
        db.commit()
    return deputado_ids


def ingest_proposicoes(db: Session, client: CamaraClient, ano: int, deputado_ids: set[int]) -> None:
    autores = client.load_csv(
        f"https://dadosabertos.camara.leg.br/arquivos/proposicoesAutores/csv/proposicoesAutores-{ano}.csv",
        f"proposicoesAutores-{ano}.csv",
    )
    autores["deputado_id"] = autores["idDeputadoAutor"].map(_to_int)
    autores = autores[autores["deputado_id"].isin(deputado_ids)]
    prop_ids = sorted({_to_int(v) for v in autores["idProposicao"].tolist() if _to_int(v)})

    props = client.load_csv(
        f"https://dadosabertos.camara.leg.br/arquivos/proposicoes/csv/proposicoes-{ano}.csv",
        f"proposicoes-{ano}.csv",
    )
    props["id"] = props["id"].map(_to_int)
    props = props[props["id"].isin(prop_ids)]

    db.execute(delete(Autoria).where(Autoria.ano == ano))
    existing_ids = {row[0] for row in db.execute(select(Proposicao.id)).all()}
    to_insert = []
    for row in props.itertuples(index=False):
        pid = int(row.id)
        payload = dict(
            sigla_tipo=row.siglaTipo if pd.notna(row.siglaTipo) else None,
            numero=_to_int(row.numero),
            ano=_to_int(row.ano) or ano,
            descricao_tipo=row.descricaoTipo if pd.notna(row.descricaoTipo) else None,
            ementa=row.ementa if pd.notna(row.ementa) else None,
            data_apresentacao=_parse_datetime(row.dataApresentacao),
        )
        if pid in existing_ids:
            db.execute(update(Proposicao).where(Proposicao.id == pid).values(**payload))
        else:
            to_insert.append(Proposicao(id=pid, **payload))
            existing_ids.add(pid)
        if len(to_insert) >= 1000:
            db.bulk_save_objects(to_insert)
            db.commit()
            to_insert.clear()
    if to_insert:
        db.bulk_save_objects(to_insert)
        db.commit()

    records = []
    seen: set[tuple[int, int]] = set()
    for row in autores.itertuples(index=False):
        pid = _to_int(row.idProposicao)
        did = _to_int(row.deputado_id)
        if not pid or not did or pid not in existing_ids:
            continue
        key = (pid, did)
        if key in seen:
            continue
        seen.add(key)
        records.append(
            Autoria(
                proposicao_id=pid,
                deputado_id=did,
                ano=ano,
                ordem_assinatura=_to_int(row.ordemAssinatura),
                proponente=_to_int(row.proponente),
            )
        )
        if len(records) >= 2000:
            db.bulk_save_objects(records)
            db.commit()
            records.clear()
    if records:
        db.bulk_save_objects(records)
        db.commit()


def ingest_presencas(db: Session, client: CamaraClient, ano: int, deputado_ids: set[int]) -> dict[int, int]:
    df = client.load_csv(
        f"https://dadosabertos.camara.leg.br/arquivos/eventosPresencaDeputados/csv/eventosPresencaDeputados-{ano}.csv",
        f"eventosPresencaDeputados-{ano}.csv",
    )
    df["deputado_id"] = df["idDeputado"].map(_to_int)
    df = df[df["deputado_id"].isin(deputado_ids)]
    counts = df.groupby("deputado_id").size().to_dict()
    return {int(k): int(v) for k, v in counts.items()}


def ingest_votos(db: Session, client: CamaraClient, ano: int, deputado_ids: set[int]) -> dict[int, dict[str, int]]:
    df = client.load_csv(
        f"https://dadosabertos.camara.leg.br/arquivos/votacoesVotos/csv/votacoesVotos-{ano}.csv",
        f"votacoesVotos-{ano}.csv",
    )
    df["deputado_id"] = df["deputado_id"].map(_to_int)
    df = df[df["deputado_id"].isin(deputado_ids)]
    df["voto"] = df["voto"].fillna("").astype(str).str.strip()
    result: dict[int, dict[str, int]] = {}
    grouped = df.groupby(["deputado_id", "voto"]).size()
    for (dep_id, voto), n in grouped.items():
        bucket = result.setdefault(int(dep_id), {"total": 0, "sim": 0, "nao": 0, "obstrucao": 0, "abstencao": 0})
        bucket["total"] += int(n)
        key = unidecode(voto).lower()
        if key in {"sim"}:
            bucket["sim"] += int(n)
        elif key in {"nao", "não"}:
            bucket["nao"] += int(n)
        elif "obstruc" in key:
            bucket["obstrucao"] += int(n)
        elif "absten" in key:
            bucket["abstencao"] += int(n)
    return result


def ingest_discursos(db: Session, client: CamaraClient, ano: int, deputado_ids: set[int], run: EtlRun) -> dict[int, int]:
    counts: dict[int, int] = {}
    ordered = sorted(deputado_ids)
    done = 0

    def fetch(dep_id: int) -> tuple[int, int]:
        local = CamaraClient()
        try:
            return dep_id, len(local.discursos(dep_id, ano))
        except Exception as exc:  # noqa: BLE001
            log.warning("Discursos falharam para %s: %s", dep_id, exc)
            return dep_id, 0

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(fetch, dep_id) for dep_id in ordered]
        for future in as_completed(futures):
            dep_id, n = future.result()
            counts[dep_id] = n
            done += 1
            if done % 40 == 0:
                _set_etapa(db, run, "discursos", f"{done}/{len(ordered)} deputados")
    return counts


def build_metricas(
    db: Session,
    ano: int,
    deputado_ids: set[int],
    presencas: dict[int, int],
    votos: dict[int, dict[str, int]],
    discursos: dict[int, int],
    mandatos: dict[int, dict] | None = None,
) -> None:
    db.execute(delete(MetricaAnual).where(MetricaAnual.ano == ano))
    db.commit()

    custo_map = {dep_id: (float(total), int(qtd)) for dep_id, total, qtd in
                 db.execute(
                     select(Despesa.deputado_id, func.coalesce(func.sum(Despesa.valor_liquido), 0), func.count(Despesa.id))
                     .where(Despesa.ano == ano)
                     .group_by(Despesa.deputado_id)
                 ).all()}

    proposicoes_total = dict(
        db.execute(
            select(Autoria.deputado_id, func.count(Autoria.id)).where(Autoria.ano == ano).group_by(Autoria.deputado_id)
        ).all()
    )
    proposicoes_prop = dict(
        db.execute(
            select(Autoria.deputado_id, func.count(Autoria.id))
            .where(Autoria.ano == ano, Autoria.proponente == 1)
            .group_by(Autoria.deputado_id)
        ).all()
    )

    rows = []
    for dep_id in deputado_ids:
        custo, n_despesas = custo_map.get(dep_id, (0.0, 0))
        n_prop = int(proposicoes_total.get(dep_id, 0))
        n_prop_p = int(proposicoes_prop.get(dep_id, 0))
        n_pres = int(presencas.get(dep_id, 0))
        n_disc = int(discursos.get(dep_id, 0))
        voto = votos.get(dep_id, {"total": 0, "sim": 0, "nao": 0, "obstrucao": 0, "abstencao": 0})
        if not any([custo, n_despesas, n_prop, n_pres, n_disc, voto["total"]]):
            continue
        mandato = (mandatos or {}).get(dep_id) or {}
        inicio_padrao, dias_padrao, parcial_padrao = periodo_exercicio(None, ano)
        dias = int(mandato.get("dias") or dias_padrao)
        inicio = mandato.get("inicio") or inicio_padrao
        parcial = bool(mandato.get("parcial", parcial_padrao))
        produtividade_bruta = (
            n_prop_p * settings.peso_proposicoes
            + voto["total"] * settings.peso_votos
            + n_disc * settings.peso_discursos
        )
        rows.append(
            MetricaAnual(
                deputado_id=dep_id,
                ano=ano,
                custo_total=float(custo),
                n_despesas=n_despesas,
                n_proposicoes=n_prop,
                n_proposicoes_proponente=n_prop_p,
                n_presencas=n_pres,
                n_discursos=n_disc,
                n_votos=voto["total"],
                n_votos_sim=voto["sim"],
                n_votos_nao=voto["nao"],
                n_votos_obstrucao=voto["obstrucao"],
                n_votos_abstencao=voto["abstencao"],
                dias_exercicio=dias,
                mandato_parcial=parcial,
                data_inicio_exercicio=inicio,
                produtividade_diaria=float(produtividade_bruta) / dias,
                custo_diario=float(custo) / dias,
            )
        )
    db.bulk_save_objects(rows)
    db.commit()
    compute_index(db, ano)


def run_etl(ano: int | None = None) -> None:
    ano = ano or settings.ano
    db = SessionLocal()
    run = EtlRun(ano=ano, status="running", etapa="inicio", mensagem="Preparando extração")
    db.add(run)
    db.commit()
    client = CamaraClient()
    try:
        _set_etapa(db, run, "deputados", "Listando deputados da 57ª legislatura")
        deputado_ids = ingest_deputados(db, client)
        log.info("Deputados únicos: %s", len(deputado_ids))
        _set_etapa(db, run, "despesas", f"Importando CEAP {ano}")
        deputado_ids = ingest_despesas(db, client, ano, deputado_ids)
        _set_etapa(db, run, "proposicoes", f"Cruzando proposições de {ano}")
        ingest_proposicoes(db, client, ano, deputado_ids)
        _set_etapa(db, run, "presencas", "Contando presenças em eventos")
        presencas = ingest_presencas(db, client, ano, deputado_ids)
        _set_etapa(db, run, "votos", "Agregando votações nominais")
        votos = ingest_votos(db, client, ano, deputado_ids)
        speech_ids = (
            set(presencas)
            | set(votos)
            | {row[0] for row in db.execute(select(Despesa.deputado_id).where(Despesa.ano == ano).distinct())}
            | {row[0] for row in db.execute(select(Autoria.deputado_id).where(Autoria.ano == ano).distinct())}
        )
        _set_etapa(db, run, "discursos", f"Consultando discursos na API ({len(speech_ids)} deputados)")
        discursos = ingest_discursos(db, client, ano, speech_ids, run)
        _set_etapa(db, run, "mandatos", f"Calculando dias em exercício em {ano}")
        mandatos = ingest_mandatos(db, ano, speech_ids, run)
        _set_etapa(db, run, "indice", "Calculando índice de custo-benefício")
        build_metricas(db, ano, deputado_ids, presencas, votos, discursos, mandatos)
        run.status = "done"
        run.etapa = "concluido"
        run.mensagem = f"ETL {ano} concluído com {len(deputado_ids)} deputados"
        run.finished_at = datetime.utcnow()
        db.commit()
    except Exception as exc:
        log.exception("ETL falhou")
        db.rollback()
        run = db.get(EtlRun, run.id) or run
        run.status = "error"
        run.mensagem = str(exc)
        run.finished_at = datetime.utcnow()
        db.commit()
        raise
    finally:
        db.close()
