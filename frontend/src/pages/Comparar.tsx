import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { brl, num, scoreTone } from "../format";

type Option = {
  id: number;
  nome: string;
  sigla_partido: string | null;
  sigla_uf: string | null;
  url_foto?: string | null;
  ranking: number | null;
};

export default function Comparar() {
  const [params, setParams] = useSearchParams();
  const [ufs, setUfs] = useState<string[]>([]);
  const [partidos, setPartidos] = useState<string[]>([]);
  const [data, setData] = useState<{ a: any; b: any } | null>(null);
  const [pickedA, setPickedA] = useState<Option | null>(null);
  const [pickedB, setPickedB] = useState<Option | null>(null);

  const a = params.get("a") || "";
  const b = params.get("b") || "";

  useEffect(() => {
    api.filtros().then((info) => {
      setUfs(info.ufs);
      setPartidos(info.partidos);
    });
  }, []);

  useEffect(() => {
    if (!a) {
      setPickedA(null);
      return;
    }
    api
      .deputado(a)
      .then((dep) =>
        setPickedA({
          id: dep.id,
          nome: dep.nome,
          sigla_partido: dep.sigla_partido,
          sigla_uf: dep.sigla_uf,
          url_foto: dep.url_foto,
          ranking: dep.ranking,
        }),
      )
      .catch(() => undefined);
  }, [a]);

  useEffect(() => {
    if (!b) {
      setPickedB(null);
      return;
    }
    api
      .deputado(b)
      .then((dep) =>
        setPickedB({
          id: dep.id,
          nome: dep.nome,
          sigla_partido: dep.sigla_partido,
          sigla_uf: dep.sigla_uf,
          url_foto: dep.url_foto,
          ranking: dep.ranking,
        }),
      )
      .catch(() => undefined);
  }, [b]);

  useEffect(() => {
    if (a && b) {
      api.comparar(a, b).then(setData).catch(() => setData(null));
    } else {
      setData(null);
    }
  }, [a, b]);

  const choose = (slot: "a" | "b", id: number) => {
    const next = new URLSearchParams(params);
    next.set(slot, String(id));
    if (slot === "a" && next.get("b") === String(id)) next.delete("b");
    if (slot === "b" && next.get("a") === String(id)) next.delete("a");
    setParams(next);
  };

  const clear = (slot: "a" | "b") => {
    const next = new URLSearchParams(params);
    next.delete(slot);
    setParams(next);
  };

  const rows = useMemo(() => {
    if (!data) return [];
    return [
      ["Ranking", `#${data.a.ranking}`, `#${data.b.ranking}`],
      ["Score", num(data.a.score_0_100, 0), num(data.b.score_0_100, 0)],
      ["Índice CB", num(data.a.indice_cb, 2), num(data.b.indice_cb, 2)],
      ["Custo CEAP", brl(data.a.custo_total), brl(data.b.custo_total)],
      ["Dias em exercício", data.a.dias_exercicio, data.b.dias_exercicio],
      ["Mandato curto", data.a.mandato_parcial ? "sim" : "não", data.b.mandato_parcial ? "sim" : "não"],
      ["Proposições", data.a.n_proposicoes_proponente, data.b.n_proposicoes_proponente],
      ["Votos nominais", data.a.n_votos, data.b.n_votos],
      ["Discursos", data.a.n_discursos, data.b.n_discursos],
      ["Presenças em eventos", data.a.n_presencas, data.b.n_presencas],
    ];
  }, [data]);

  return (
    <section style={{ padding: "36px 0 48px" }}>
      <div className="kicker">Comparação</div>
      <h1>Dois mandatos, a mesma régua.</h1>
      <p className="compare-hint">
        {!a
          ? "1. Busque ou filtre e selecione o primeiro deputado."
          : !b
            ? "2. Agora escolha com quem comparar."
            : "Para trocar alguém, use o botão Trocar no card correspondente."}
      </p>
      <div className="compare">
        <Picker
          label="Deputado A"
          step="1"
          ufs={ufs}
          partidos={partidos}
          selected={pickedA}
          excludeId={pickedB?.id}
          onPick={(id) => choose("a", id)}
          onClear={() => clear("a")}
        />
        <Picker
          label="Deputado B"
          step="2"
          ufs={ufs}
          partidos={partidos}
          selected={pickedB}
          excludeId={pickedA?.id}
          disabled={!a}
          onPick={(id) => choose("b", id)}
          onClear={() => clear("b")}
        />
      </div>

      {data && (
        <>
          <div className="compare" style={{ marginTop: 24 }}>
            {[data.a, data.b].map((dep) => (
              <div className="panel" key={dep.id}>
                <Link to={`/deputado/${dep.id}`} className="who">
                  <img className="avatar" src={dep.url_foto || ""} alt="" />
                  <div>
                    <strong>{dep.nome}</strong>
                    <div className="muted">
                      {dep.sigla_partido} · {dep.sigla_uf}
                    </div>
                  </div>
                </Link>
                <p>
                  Score <span className={`score ${scoreTone(dep.score_0_100)}`}>{num(dep.score_0_100, 0)}</span>
                </p>
              </div>
            ))}
          </div>
          <div className="panel" style={{ marginTop: 16 }}>
            <table>
              <thead>
                <tr>
                  <th>Métrica</th>
                  <th>{data.a.nome}</th>
                  <th>{data.b.nome}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row[0]}>
                    <td>{row[0]}</td>
                    <td>{row[1]}</td>
                    <td>{row[2]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

function Picker({
  label,
  step,
  ufs,
  partidos,
  selected,
  excludeId,
  disabled,
  onPick,
  onClear,
}: {
  label: string;
  step: string;
  ufs: string[];
  partidos: string[];
  selected: Option | null;
  excludeId?: number;
  disabled?: boolean;
  onPick: (id: number) => void;
  onClear: () => void;
}) {
  const [q, setQ] = useState("");
  const [uf, setUf] = useState("");
  const [partido, setPartido] = useState("");
  const [options, setOptions] = useState<Option[]>([]);

  useEffect(() => {
    if (disabled || selected) return;
    api.buscar(q, uf, partido).then(setOptions).catch(() => setOptions([]));
  }, [q, uf, partido, disabled, selected]);

  const visible = options.filter((opt) => opt.id !== excludeId);

  return (
    <div className="panel">
      <h2>
        {label} <span className="muted">· passo {step}</span>
      </h2>
      {selected ? (
        <div className="picked">
          <div className="who">
            <img className="avatar" src={selected.url_foto || ""} alt="" />
            <div>
              <strong>{selected.nome}</strong>
              <div className="muted">
                {selected.sigla_partido}/{selected.sigla_uf} · #{selected.ranking}
              </div>
            </div>
          </div>
          <button type="button" onClick={onClear}>
            Trocar
          </button>
        </div>
      ) : disabled ? (
        <p className="muted">Selecione o deputado A para liberar este lado.</p>
      ) : (
        <>
          <div className="filters">
            <input
              placeholder="Buscar deputado"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              autoComplete="off"
            />
            <select value={uf} onChange={(e) => setUf(e.target.value)}>
              <option value="">Todas as UFs</option>
              {ufs.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
            <select value={partido} onChange={(e) => setPartido(e.target.value)}>
              <option value="">Todos os partidos</option>
              {partidos.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          <div className="prop-list" style={{ marginTop: 12 }}>
            {visible.slice(0, 8).map((opt) => (
              <button key={opt.id} className="prop" type="button" onClick={() => onPick(opt.id)}>
                {opt.nome}{" "}
                <span className="muted">
                  {opt.sigla_partido}/{opt.sigla_uf} · #{opt.ranking}
                </span>
              </button>
            ))}
            {!visible.length && <p className="muted">Nenhum deputado com esses filtros.</p>}
          </div>
        </>
      )}
    </div>
  );
}
