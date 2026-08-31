import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  ZAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { api } from "../api";
import { brl, num, scoreTone } from "../format";
import type { MetaResponse, RankingItem, ScatterPoint, StatsResponse } from "../types";

const PER_PAGE = 25;

export default function Ranking() {
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [itens, setItens] = useState<RankingItem[]>([]);
  const [scatter, setScatter] = useState<ScatterPoint[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [uf, setUf] = useState("");
  const [partido, setPartido] = useState("");
  const [ufs, setUfs] = useState<string[]>([]);
  const [partidos, setPartidos] = useState<string[]>([]);
  const [ordem, setOrdem] = useState("ranking");
  const [dir, setDir] = useState<"asc" | "desc">("asc");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.meta().then(setMeta).catch(() => undefined);
    const timer = window.setInterval(() => {
      api.meta().then(setMeta).catch(() => undefined);
    }, 4000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    api.filtros().then((data) => {
      setUfs(data.ufs);
      setPartidos(data.partidos);
    });
    api.stats().then(setStats).catch(() => undefined);
  }, [meta?.etl_status]);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.ranking({ q, uf, partido, page, per_page: PER_PAGE, ordem, dir }),
      api.scatter({ q, uf, partido }),
    ])
      .then(([ranking, points]) => {
        setItens(ranking.itens);
        setTotal(ranking.total);
        setScatter(points);
      })
      .finally(() => setLoading(false));
  }, [q, uf, partido, page, ordem, dir, meta?.n_deputados]);

  const ready = (meta?.n_deputados || 0) > 0;
  const pages = Math.max(1, Math.ceil(total / PER_PAGE));

  const sort = (key: string) => {
    if (ordem === key) setDir(dir === "asc" ? "desc" : "asc");
    else {
      setOrdem(key);
      setDir(key === "ranking" ? "asc" : "desc");
    }
    setPage(1);
  };

  const chartData = useMemo(
    () => scatter.map((p) => ({ ...p, custoMil: (p.custo_30d || p.custo_total) / 1000 })),
    [scatter],
  );

  return (
    <>
      <section className="hero">
        <div>
          <div className="kicker">Câmara dos Deputados · 2026</div>
          <h1>Quem entrega mais atividade legislativa por real gasto.</h1>
          <p className="lede">
            O Índice CB compara atividade legislativa e CEAP em taxas por tempo de mandato, com z-scores.
            Não é um ranking de “melhor deputado” — é custo-benefício da atuação registrada, na mesma janela de tempo.
          </p>
        </div>
        <div className="card" style={{ padding: 18 }}>
          <div className="kicker">Fórmula</div>
          <p className="formula">
            P/30d = (prop×2 + votos×1 + discursos×0,5) × 30 / dias
            <br />
            CB = z(P/30d) − z(log(custo/30d + 1))
          </p>
        </div>
      </section>

      {!ready && (
        <div className="banner">
          Importando os dados oficiais de 2026{meta?.etl_etapa ? ` · etapa: ${meta.etl_etapa}` : ""}.
          {meta?.etl_mensagem ? ` ${meta.etl_mensagem}` : " Isso pode levar alguns minutos na primeira execução."}
        </div>
      )}

      <div className="stats">
        <div className="stat">
          <span>Deputados em 2026</span>
          <b>{num(stats?.n_deputados || 0)}</b>
        </div>
        <div className="stat">
          <span>CEAP no ano</span>
          <b>{brl(stats?.custo_total || 0)}</b>
        </div>
        <div className="stat">
          <span>Proposições (proponente)</span>
          <b>{num(stats?.proposicoes_total || 0)}</b>
        </div>
        <div className="stat">
          <span>Índice médio</span>
          <b>{num(stats?.indice_medio || 0, 2)}</b>
        </div>
      </div>

      <div className="filters">
        <input
          placeholder="Buscar deputado"
          value={q}
          onChange={(e) => {
            setPage(1);
            setQ(e.target.value);
          }}
        />
        <select
          value={uf}
          onChange={(e) => {
            setPage(1);
            setUf(e.target.value);
          }}
        >
          <option value="">Todas as UFs</option>
          {ufs.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
        <select
          value={partido}
          onChange={(e) => {
            setPage(1);
            setPartido(e.target.value);
          }}
        >
          <option value="">Todos os partidos</option>
          {partidos.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
      </div>

      <div className="grid-2">
        <div className="panel">
          <h2>Ranking {ready ? `· ${total}` : ""}</h2>
          {loading && !itens.length ? (
            <div className="loading">Carregando ranking…</div>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th onClick={() => sort("ranking")}>#</th>
                    <th onClick={() => sort("nome")}>Deputado</th>
                    <th onClick={() => sort("custo")}>Custo</th>
                    <th onClick={() => sort("proposicoes")}>Prop.</th>
                    <th onClick={() => sort("votos")}>Votos</th>
                    <th onClick={() => sort("discursos")}>Discursos</th>
                    <th onClick={() => sort("indice")}>Índice CB</th>
                    <th onClick={() => sort("score")}>Score</th>
                  </tr>
                </thead>
                <tbody>
                  {itens.map((item) => (
                    <tr key={item.deputado.id}>
                      <td>{item.ranking}</td>
                      <td>
                        <Link to={`/deputado/${item.deputado.id}`} className="who">
                          <img className="avatar" src={item.deputado.url_foto || ""} alt="" />
                          <span>
                            {item.deputado.nome}
                            <div className="muted">
                              {item.deputado.sigla_partido} · {item.deputado.sigla_uf}
                              {item.mandato_parcial ? <span className="tag warn"> mandato curto</span> : null}
                            </div>
                          </span>
                        </Link>
                      </td>
                      <td>{item.custo_total > 0 ? brl(item.custo_total) : <span className="muted">sem CEAP</span>}</td>
                      <td>{item.n_proposicoes_proponente}</td>
                      <td>{item.n_votos}</td>
                      <td>{item.n_discursos}</td>
                      <td>{num(item.indice_cb, 2)}</td>
                      <td>
                        <span className={`score ${scoreTone(item.score_0_100)}`}>{num(item.score_0_100, 0)}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="pager">
            <span>
              Página {page} de {pages}
            </span>
            <div>
              <button disabled={page <= 1} onClick={() => setPage(page - 1)}>
                Anterior
              </button>{" "}
              <button disabled={page >= pages} onClick={() => setPage(page + 1)}>
                Próxima
              </button>
            </div>
          </div>
        </div>

        <div className="panel">
          <h2>Custo × produtividade (equivalente a 30 dias)</h2>
          <p className="muted">Eixos em taxa mensal equivalente, para não misturar mandato de 30 dias com mandato de 8 meses.</p>
          <div style={{ height: 420 }}>
            <ResponsiveContainer>
              <ScatterChart>
                <CartesianGrid stroke="#334332" />
                <XAxis
                  dataKey="custoMil"
                  name="Custo"
                  tick={{ fill: "#b7c0ad", fontSize: 12 }}
                  tickFormatter={(v) => `${num(v, 0)}k`}
                />
                <YAxis dataKey="produtividade" name="Produtividade" tick={{ fill: "#b7c0ad", fontSize: 12 }} />
                <ZAxis dataKey="score_0_100" range={[40, 160]} />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  content={({ payload }) => {
                    const p = payload?.[0]?.payload as ScatterPoint | undefined;
                    if (!p) return null;
                    return (
                      <div className="card" style={{ padding: 10 }}>
                        <strong>{p.nome}</strong>
                        <div className="muted">
                          {p.sigla_partido} · {p.sigla_uf}
                        </div>
                        <div>{brl(p.custo_total)}</div>
                        <div>Produtividade {num(p.produtividade, 1)}</div>
                        <div>Índice {num(p.indice_cb, 2)}</div>
                      </div>
                    );
                  }}
                />
                <Scatter data={chartData} fill="#e2b657" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </>
  );
}
