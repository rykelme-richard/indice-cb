import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import { brl, meses, num, scoreTone } from "../format";
import type { DeputadoDetalhe } from "../types";

export default function Deputado() {
  const { id } = useParams();
  const [data, setData] = useState<DeputadoDetalhe | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    api
      .deputado(id)
      .then(setData)
      .catch(() => setError("Não foi possível carregar este deputado."));
  }, [id]);

  if (error) return <div className="empty">{error}</div>;
  if (!data) return <div className="loading">Carregando perfil…</div>;

  const maxCat = Math.max(...data.despesas_por_categoria.map((c) => c.valor), 1);

  return (
    <>
      <section className="profile-head">
        <img className="avatar-lg" src={data.url_foto || ""} alt={data.nome} />
        <div>
          <div className="kicker">
            {data.sigla_partido} · {data.sigla_uf} · 2026
          </div>
          <h1>{data.nome}</h1>
          <p className="muted">
            {data.nome_civil || "Deputado federal"} · ranking #{data.ranking} · {data.dias_exercicio} dias em 2026
            {data.mandato_parcial ? " · mandato curto" : ""}
          </p>
          {data.mandato_parcial ? (
            <div className="banner" style={{ marginTop: 12 }}>
              Mandato curto neste recorte ({data.dias_exercicio} dias). Totais absolutos não são comparáveis com quem
              esteve o ano inteiro; o índice já usa taxas, mas a amostra ainda é pequena.
            </div>
          ) : null}
          <Link to={`/comparar?a=${data.id}`}>Comparar com outro</Link>
        </div>
        <div className="big-score">
          <span className="muted">Score 0–100</span>
          <strong className={scoreTone(data.score_0_100)}>{num(data.score_0_100, 0)}</strong>
          <div>Índice CB {num(data.indice_cb, 2)}</div>
        </div>
      </section>

      <div className="metrics">
        <div className="stat">
          <span>Custo CEAP</span>
          <b>{brl(data.custo_total)}</b>
        </div>
        <div className="stat">
          <span>Proposições (proponente)</span>
          <b>{data.n_proposicoes_proponente}</b>
        </div>
        <div className="stat">
          <span>Votos nominais</span>
          <b>{data.n_votos}</b>
        </div>
        <div className="stat">
          <span>Discursos</span>
          <b>{data.n_discursos}</b>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel">
          <h2>Onde está na distribuição de 2026</h2>
          <p className="muted">
            Z-score: 0 é a média. Positivo em produtividade é acima da média; positivo em custo é gastar mais que a
            média. Índice = z produtividade − z custo.
          </p>
          <p>
            Produtividade (30 dias) {num(data.produtividade, 1)} · z = {num(data.z_produtividade, 2)}
          </p>
          <div className="bar">
            <span style={{ width: `${Math.max(0, Math.min(100, ((data.z_produtividade + 3) / 6) * 100))}%` }} />
          </div>
          <p>
            Custo equivalente a 30 dias {brl(data.custo_diario * 30)} · z log = {num(data.z_custo, 2)}
          </p>
          <div className="bar">
            <span style={{ width: `${Math.max(0, Math.min(100, ((data.z_custo + 3) / 6) * 100))}%` }} />
          </div>
          <p className="muted">
            {data.n_presencas} presenças em eventos (comissões e outros) — fora do índice · {data.n_votos} votos
            nominais
          </p>
        </div>
        <div className="panel">
          <h2>Gastos por mês</h2>
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={data.despesas_por_mes.map((m) => ({ ...m, label: meses[m.mes - 1] }))}>
                <CartesianGrid stroke="#334332" vertical={false} />
                <XAxis dataKey="label" tick={{ fill: "#b7c0ad" }} />
                <YAxis tick={{ fill: "#b7c0ad" }} tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v: number) => brl(v)} />
                <Bar dataKey="valor" fill="#e2b657" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="panel">
          <h2>CEAP por categoria</h2>
          {data.despesas_por_categoria.map((cat) => (
            <div key={cat.tipo} style={{ marginBottom: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <span>{cat.tipo}</span>
                <strong>{brl(cat.valor)}</strong>
              </div>
              <div className="bar">
                <span style={{ width: `${(cat.valor / maxCat) * 100}%` }} />
              </div>
            </div>
          ))}
        </div>
        <div className="panel">
          <h2>Votos nominais</h2>
          <div style={{ height: 240 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={[
                    { name: "Sim", value: data.n_votos_sim },
                    { name: "Não", value: data.n_votos_nao },
                    { name: "Obstrução", value: data.n_votos_obstrucao },
                    { name: "Abstenção", value: data.n_votos_abstencao },
                  ]}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={50}
                  outerRadius={80}
                >
                  <Cell fill="#8fcead" />
                  <Cell fill="#e07a5f" />
                  <Cell fill="#e2b657" />
                  <Cell fill="#7d8a78" />
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="panel" style={{ marginBottom: 36 }}>
        <h2>Proposições recentes</h2>
        <div className="prop-list">
          {data.proposicoes.map((p) => (
            <article className="prop" key={`${p.id}-${p.proponente}`}>
              <span className="tag">
                {p.sigla_tipo} {p.numero}/{p.ano}
              </span>{" "}
              {p.proponente === 1 ? <span className="tag">proponente</span> : null}
              <p>{p.ementa}</p>
            </article>
          ))}
          {!data.proposicoes.length && <p className="muted">Nenhuma proposição encontrada para 2026.</p>}
        </div>
      </div>
    </>
  );
}
