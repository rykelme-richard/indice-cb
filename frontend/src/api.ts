import type {
  DeputadoDetalhe,
  MetaResponse,
  RankingResponse,
  ScatterPoint,
  StatsResponse,
} from "./types";

const BASE = "";

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${BASE}${path}`);
  if (!response.ok) {
    throw new Error(`Falha ao carregar ${path}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  meta: () => get<MetaResponse>("/api/meta"),
  filtros: () => get<{ partidos: string[]; ufs: string[] }>("/api/filtros"),
  ranking: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") query.set(key, String(value));
    });
    return get<RankingResponse>(`/api/ranking?${query.toString()}`);
  },
  scatter: (params: Record<string, string | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value) query.set(key, value);
    });
    return get<ScatterPoint[]>(`/api/scatter?${query.toString()}`);
  },
  stats: () => get<StatsResponse>("/api/stats"),
  deputado: (id: string) => get<DeputadoDetalhe>(`/api/deputados/${id}`),
  buscar: (q = "", uf = "", partido = "") => {
    const query = new URLSearchParams();
    if (q) query.set("q", q);
    if (uf) query.set("uf", uf);
    if (partido) query.set("partido", partido);
    return get<
      { id: number; nome: string; sigla_partido: string | null; sigla_uf: string | null; url_foto: string | null; ranking: number | null }[]
    >(`/api/deputados?${query.toString()}`);
  },
  comparar: (a: string, b: string) => get<{ ano: number; a: DeputadoDetalhe; b: DeputadoDetalhe }>(`/api/comparar?a=${a}&b=${b}`),
};
