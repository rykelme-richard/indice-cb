export default function Metodologia() {
  return (
    <section style={{ padding: "36px 0 48px", maxWidth: 760 }}>
      <div className="kicker">Como o índice é calculado</div>
      <h1>Uma medida de custo-benefício, não de qualidade política.</h1>
      <p className="lede">
        O Índice CB parte de um problema simples: gasto público sem contexto vira ranking de quem viaja mais.
        Aqui o custo só faz sentido quando é lido junto da atividade legislativa, no mesmo tempo de mandato.
      </p>

      <h2>Por que não é mais uma razão</h2>
      <p>
        A versão anterior dividia produtividade normalizada por custo normalizado. Quem tinha CEAP zero (suplente,
        mandato curto, reembolso ainda não processado) fazia o denominador tender a zero e disparava para o 1º
        lugar. Isso era artefato da fórmula, não eficiência. A versão atual usa <strong>diferença de z-scores</strong>,
        que não explode perto de zero.
      </p>

      <h2>Custo</h2>
      <p>
        Soma do valor líquido da <strong>CEAP</strong> em 2026. O valor entra como <em>taxa</em>: custo por dia em
        exercício, convertido para equivalente de 30 dias. Antes do z-score aplicamos <code>log(custo + 1)</code> para
        comprimir a cauda de quem gasta muito pouco ou muito.
      </p>

      <h2>Benefício / produtividade</h2>
      <p>Também em taxa por 30 dias de mandato:</p>
      <p className="formula">
        P/30d = (proposições como proponente × 2 + votos nominais × 1 + discursos × 0,5) × 30 / dias em exercício
      </p>
      <ul>
        <li>
          <strong>Proposições:</strong> autoria em que o parlamentar figura como proponente (primeiro signatário).
        </li>
        <li>
          <strong>Votos nominais:</strong> presença nas votações nominais — o sinal de “estar no plenário decidindo”,
          não o conteúdo do voto. Eventos de comissão continuam no perfil, mas <em>não entram</em> no índice: quem
          integra mais comissões teria mais oportunidades de pontuar presença.
        </li>
        <li>
          <strong>Discursos:</strong> pronunciamentos no endpoint oficial.
        </li>
      </ul>
      <p>
        Os pesos 2, 1 e 0,5 são <strong>escolha de design</strong>, não uma métrica oficial da Câmara. Mudá-los
        altera o ranking; o importante é que sejam explícitos e iguais para todo mundo.
      </p>

      <h2>Dias em exercício</h2>
      <p>
        O início é a data do status atual na API da Câmara, cortada em 1º de janeiro de 2026. O fim é hoje (ou 31
        de dezembro). Deputados com menos de 120 dias no ano, ou que só assumiram depois de janeiro, recebem a
        etiqueta <strong>mandato curto</strong>: a comparação com quem cumpriu o ano inteiro continua visível, mas
        marcada como frágil.
      </p>

      <h2>Índice e score</h2>
      <p className="formula">Índice CB = z(P/30d) − z(log(custo/30d + 1))</p>
      <p>
        z-score diz quantos desvios-padrão a pessoa está acima ou abaixo da média de 2026. Produzir mais que a
        média sobe o índice; gastar mais que a média desce. Não há divisão, então CEAP zero não manda ninguém ao
        infinito.
      </p>
      <p>
        O <strong>score 0–100</strong> só existe para leitura. Custo (em log) e produtividade são winsorizados
        nos 2% mais extremos <em>antes</em> do z-score, para CEAP zero não virar um desvio-padrão de −8.
        O Índice CB também é capado nos 2% das pontas antes do Min-Max, para o meio da tabela não ser
        esmagado. O ranking usa o Índice CB (já com entradas capadas), não o score.
      </p>

      <h2>O que este número não diz</h2>
      <ul>
        <li>Não avalia se o projeto é bom, constitucional ou alinhado ao eleitor.</li>
        <li>Não inclui salário, verba de gabinete completa nem emendas parlamentares.</li>
        <li>Um requerimento e um projeto de lei de mérito não têm o mesmo peso político.</li>
        <li>Mandato curto continua sendo comparação imperfeita — por isso o aviso no ranking.</li>
        <li>2026 ainda está em curso; os totais crescem ao longo do ano.</li>
      </ul>
    </section>
  );
}
