from datetime import date, datetime

from pydantic import BaseModel


class DeputadoResumo(BaseModel):
    id: int
    nome: str
    sigla_partido: str | None
    sigla_uf: str | None
    url_foto: str | None
    situacao: str | None

    model_config = {"from_attributes": True}


class RankingItem(BaseModel):
    ranking: int | None
    deputado: DeputadoResumo
    custo_total: float
    n_proposicoes: int
    n_proposicoes_proponente: int
    n_presencas: int
    n_discursos: int
    n_votos: int
    dias_exercicio: int
    mandato_parcial: bool
    produtividade: float
    produtividade_diaria: float
    custo_diario: float
    z_produtividade: float
    z_custo: float
    custo_norm: float
    prod_norm: float
    indice_cb: float
    score_0_100: float


class RankingResponse(BaseModel):
    ano: int
    total: int
    page: int
    per_page: int
    itens: list[RankingItem]


class DespesaCategoria(BaseModel):
    tipo: str
    valor: float
    quantidade: int


class DespesaMensal(BaseModel):
    mes: int
    valor: float


class ProposicaoItem(BaseModel):
    id: int
    sigla_tipo: str | None
    numero: int | None
    ano: int
    descricao_tipo: str | None
    ementa: str | None
    data_apresentacao: datetime | None
    proponente: int | None


class DeputadoDetalhe(BaseModel):
    id: int
    nome: str
    nome_civil: str | None
    sigla_partido: str | None
    sigla_uf: str | None
    url_foto: str | None
    email: str | None
    situacao: str | None
    condicao_eleitoral: str | None
    sexo: str | None
    data_nascimento: date | None
    municipio_nascimento: str | None
    uf_nascimento: str | None
    escolaridade: str | None
    ano: int
    ranking: int | None
    custo_total: float
    n_despesas: int
    n_proposicoes: int
    n_proposicoes_proponente: int
    n_presencas: int
    n_discursos: int
    n_votos: int
    n_votos_sim: int
    n_votos_nao: int
    n_votos_obstrucao: int
    n_votos_abstencao: int
    dias_exercicio: int
    mandato_parcial: bool
    data_inicio_exercicio: date | None
    produtividade: float
    produtividade_diaria: float
    custo_diario: float
    z_produtividade: float
    z_custo: float
    custo_norm: float
    prod_norm: float
    indice_cb: float
    score_0_100: float
    despesas_por_categoria: list[DespesaCategoria]
    despesas_por_mes: list[DespesaMensal]
    proposicoes: list[ProposicaoItem]


class MetaResponse(BaseModel):
    ano: int
    etl_status: str
    etl_etapa: str | None
    etl_mensagem: str | None
    etl_started_at: datetime | None
    etl_finished_at: datetime | None
    n_deputados: int
    pesos: dict[str, float]


class StatsResponse(BaseModel):
    ano: int
    n_deputados: int
    custo_total: float
    custo_medio: float
    indice_medio: float
    proposicoes_total: int
    presencas_total: int
    discursos_total: int
    top_partidos: list[dict]
    dispersao: list[dict]


class ScatterPoint(BaseModel):
    id: int
    nome: str
    sigla_partido: str | None
    sigla_uf: str | None
    custo_total: float
    custo_30d: float
    produtividade: float
    indice_cb: float
    score_0_100: float
    ranking: int | None
    mandato_parcial: bool
