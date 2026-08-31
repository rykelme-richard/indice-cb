export type DeputadoResumo = {
  id: number;
  nome: string;
  sigla_partido: string | null;
  sigla_uf: string | null;
  url_foto: string | null;
  situacao: string | null;
};

export type RankingItem = {
  ranking: number | null;
  deputado: DeputadoResumo;
  custo_total: number;
  n_proposicoes: number;
  n_proposicoes_proponente: number;
  n_presencas: number;
  n_discursos: number;
  n_votos: number;
  dias_exercicio: number;
  mandato_parcial: boolean;
  produtividade: number;
  produtividade_diaria: number;
  custo_diario: number;
  z_produtividade: number;
  z_custo: number;
  custo_norm: number;
  prod_norm: number;
  indice_cb: number;
  score_0_100: number;
};

export type RankingResponse = {
  ano: number;
  total: number;
  page: number;
  per_page: number;
  itens: RankingItem[];
};

export type MetaResponse = {
  ano: number;
  etl_status: string;
  etl_etapa: string | null;
  etl_mensagem: string | null;
  etl_started_at: string | null;
  etl_finished_at: string | null;
  n_deputados: number;
  pesos: Record<string, number>;
};

export type StatsResponse = {
  ano: number;
  n_deputados: number;
  custo_total: number;
  custo_medio: number;
  indice_medio: number;
  proposicoes_total: number;
  presencas_total: number;
  discursos_total: number;
  top_partidos: { partido: string; indice_medio: number; custo_total: number; n: number }[];
  dispersao: {
    id: number;
    nome: string;
    partido: string | null;
    uf: string | null;
    custo: number;
    produtividade: number;
    indice: number;
    score: number;
  }[];
};

export type ScatterPoint = {
  id: number;
  nome: string;
  sigla_partido: string | null;
  sigla_uf: string | null;
  custo_total: number;
  custo_30d: number;
  produtividade: number;
  indice_cb: number;
  score_0_100: number;
  ranking: number | null;
  mandato_parcial: boolean;
};

export type DeputadoDetalhe = {
  id: number;
  nome: string;
  nome_civil: string | null;
  sigla_partido: string | null;
  sigla_uf: string | null;
  url_foto: string | null;
  email: string | null;
  situacao: string | null;
  ano: number;
  ranking: number | null;
  custo_total: number;
  n_despesas: number;
  n_proposicoes: number;
  n_proposicoes_proponente: number;
  n_presencas: number;
  n_discursos: number;
  n_votos: number;
  n_votos_sim: number;
  n_votos_nao: number;
  n_votos_obstrucao: number;
  n_votos_abstencao: number;
  dias_exercicio: number;
  mandato_parcial: boolean;
  data_inicio_exercicio: string | null;
  produtividade: number;
  produtividade_diaria: number;
  custo_diario: number;
  z_produtividade: number;
  z_custo: number;
  custo_norm: number;
  prod_norm: number;
  indice_cb: number;
  score_0_100: number;
  despesas_por_categoria: { tipo: string; valor: number; quantidade: number }[];
  despesas_por_mes: { mes: number; valor: number }[];
  proposicoes: {
    id: number;
    sigla_tipo: string | null;
    numero: number | null;
    ano: number;
    descricao_tipo: string | null;
    ementa: string | null;
    data_apresentacao: string | null;
    proponente: number | null;
  }[];
};
