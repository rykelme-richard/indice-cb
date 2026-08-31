from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Deputado(Base):
    __tablename__ = "deputados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(200), index=True)
    nome_civil: Mapped[str | None] = mapped_column(String(250))
    nome_normalizado: Mapped[str] = mapped_column(String(250), index=True)
    sigla_partido: Mapped[str | None] = mapped_column(String(30), index=True)
    sigla_uf: Mapped[str | None] = mapped_column(String(2), index=True)
    url_foto: Mapped[str | None] = mapped_column(String(500))
    email: Mapped[str | None] = mapped_column(String(200))
    situacao: Mapped[str | None] = mapped_column(String(80))
    condicao_eleitoral: Mapped[str | None] = mapped_column(String(80))
    id_legislatura: Mapped[int | None] = mapped_column(Integer)
    sexo: Mapped[str | None] = mapped_column(String(2))
    data_nascimento: Mapped[date | None] = mapped_column(Date)
    municipio_nascimento: Mapped[str | None] = mapped_column(String(120))
    uf_nascimento: Mapped[str | None] = mapped_column(String(2))
    escolaridade: Mapped[str | None] = mapped_column(String(120))

    metricas: Mapped[list["MetricaAnual"]] = relationship(back_populates="deputado")


class Despesa(Base):
    __tablename__ = "despesas"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    deputado_id: Mapped[int] = mapped_column(ForeignKey("deputados.id"), index=True)
    ano: Mapped[int] = mapped_column(Integer, index=True)
    mes: Mapped[int | None] = mapped_column(Integer)
    tipo: Mapped[str | None] = mapped_column(String(200), index=True)
    fornecedor: Mapped[str | None] = mapped_column(String(300))
    cnpj_cpf: Mapped[str | None] = mapped_column(String(40))
    valor_liquido: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    valor_documento: Mapped[float | None] = mapped_column(Numeric(14, 2))
    data_emissao: Mapped[date | None] = mapped_column(Date)
    url_documento: Mapped[str | None] = mapped_column(String(500))
    ide_documento: Mapped[str | None] = mapped_column(String(40))


class Proposicao(Base):
    __tablename__ = "proposicoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sigla_tipo: Mapped[str | None] = mapped_column(String(20), index=True)
    numero: Mapped[int | None] = mapped_column(Integer)
    ano: Mapped[int] = mapped_column(Integer, index=True)
    descricao_tipo: Mapped[str | None] = mapped_column(String(200))
    ementa: Mapped[str | None] = mapped_column(Text)
    data_apresentacao: Mapped[datetime | None] = mapped_column(DateTime)


class Autoria(Base):
    __tablename__ = "autorias"
    __table_args__ = (UniqueConstraint("proposicao_id", "deputado_id", name="uq_autoria"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    proposicao_id: Mapped[int] = mapped_column(ForeignKey("proposicoes.id"), index=True)
    deputado_id: Mapped[int] = mapped_column(ForeignKey("deputados.id"), index=True)
    ano: Mapped[int] = mapped_column(Integer, index=True)
    ordem_assinatura: Mapped[int | None] = mapped_column(Integer)
    proponente: Mapped[int | None] = mapped_column(Integer)


class MetricaAnual(Base):
    __tablename__ = "metricas_anuais"
    __table_args__ = (UniqueConstraint("deputado_id", "ano", name="uq_metrica_dep_ano"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    deputado_id: Mapped[int] = mapped_column(ForeignKey("deputados.id"), index=True)
    ano: Mapped[int] = mapped_column(Integer, index=True)
    custo_total: Mapped[float] = mapped_column(Float, default=0)
    n_despesas: Mapped[int] = mapped_column(Integer, default=0)
    n_proposicoes: Mapped[int] = mapped_column(Integer, default=0)
    n_proposicoes_proponente: Mapped[int] = mapped_column(Integer, default=0)
    n_presencas: Mapped[int] = mapped_column(Integer, default=0)
    n_discursos: Mapped[int] = mapped_column(Integer, default=0)
    n_votos: Mapped[int] = mapped_column(Integer, default=0)
    n_votos_sim: Mapped[int] = mapped_column(Integer, default=0)
    n_votos_nao: Mapped[int] = mapped_column(Integer, default=0)
    n_votos_obstrucao: Mapped[int] = mapped_column(Integer, default=0)
    n_votos_abstencao: Mapped[int] = mapped_column(Integer, default=0)
    dias_exercicio: Mapped[int] = mapped_column(Integer, default=1)
    mandato_parcial: Mapped[bool] = mapped_column(Boolean, default=False)
    data_inicio_exercicio: Mapped[date | None] = mapped_column(Date)
    produtividade_diaria: Mapped[float] = mapped_column(Float, default=0)
    custo_diario: Mapped[float] = mapped_column(Float, default=0)
    z_produtividade: Mapped[float] = mapped_column(Float, default=0)
    z_custo: Mapped[float] = mapped_column(Float, default=0)
    produtividade: Mapped[float] = mapped_column(Float, default=0)
    custo_norm: Mapped[float] = mapped_column(Float, default=0)
    prod_norm: Mapped[float] = mapped_column(Float, default=0)
    indice_cb: Mapped[float] = mapped_column(Float, default=0)
    score_0_100: Mapped[float] = mapped_column(Float, default=0)
    ranking: Mapped[int | None] = mapped_column(Integer, index=True)

    deputado: Mapped[Deputado] = relationship(back_populates="metricas")


class EtlRun(Base):
    __tablename__ = "etl_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ano: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(20), default="running")
    etapa: Mapped[str | None] = mapped_column(String(120))
    mensagem: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
