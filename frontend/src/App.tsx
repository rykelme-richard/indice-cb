import { NavLink, Route, Routes } from "react-router-dom";
import Ranking from "./pages/Ranking";
import Deputado from "./pages/Deputado";
import Metodologia from "./pages/Metodologia";
import Comparar from "./pages/Comparar";

export default function App() {
  return (
    <>
      <header className="topbar">
        <div className="shell topbar-inner">
          <NavLink to="/" className="brand">
            <span className="mark">CB</span>
            Índice CB
          </NavLink>
          <nav className="nav">
            <NavLink to="/" end>
              Ranking
            </NavLink>
            <NavLink to="/comparar">Comparar</NavLink>
            <NavLink to="/metodologia">Metodologia</NavLink>
          </nav>
        </div>
      </header>
      <main className="shell">
        <Routes>
          <Route path="/" element={<Ranking />} />
          <Route path="/deputado/:id" element={<Deputado />} />
          <Route path="/comparar" element={<Comparar />} />
          <Route path="/metodologia" element={<Metodologia />} />
        </Routes>
      </main>
      <footer>
        <div className="shell">
          Dados oficiais da Câmara dos Deputados · CEAP, proposições, presenças, discursos e votações nominais de 2026.
          O índice é uma leitura analítica, não um julgamento moral da atuação parlamentar.
        </div>
      </footer>
    </>
  );
}
