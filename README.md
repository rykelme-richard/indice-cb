# Índice CB

**Quanto da atividade legislativa de um deputado cabe em cada real da Cota Parlamentar.**

Não é um ranking de “melhor deputado”. É uma leitura de **custo-benefício** da 57ª Legislatura, ano **2026**: cruza a CEAP com proposições, votos nominais e discursos, no mesmo tempo de mandato.

> Um requerimento e um projeto de lei não têm o mesmo peso político. Este índice não julga mérito — mede o que a Câmara registra, e deixa as conclusões com você.

---

## O problema

Gastos da CEAP isolados viram um ranking de quem viaja mais. Produtividade isolada favorece quem apresenta centenas de requerimentos. Sem o tempo de mandato, um suplente de outubro “perde” para quem esteve o ano inteiro — ou, pior, ganha se a conta for uma razão com denominador perto de zero.

O Índice CB trata os três ao mesmo tempo.

## A fórmula

Tudo entra como **taxa equivalente a 30 dias** em exercício:

```
P/30d = (proposições como proponente × 2
       + votos nominais × 1
       + discursos × 0,5)
       × 30 / dias em exercício

CB = z(P/30d) − z(log(custo CEAP/30d + 1))
```

- **z-score** compara cada deputado com a média de 2026. Produzir acima da média sobe; gastar acima da média desce.
- Não há divisão por custo. CEAP zero não dispara o índice ao infinito.
- Os 2% mais extremos de custo e de produtividade são capados **antes** do z-score. O score 0–100 também capa as pontas, para o meio da tabela não ser esmagado.
- Os pesos 2, 1 e 0,5 são **escolha de desenho**, não métrica oficial da Câmara.
- Mandato com menos de 120 dias no ano (ou posse depois de janeiro) aparece com aviso: a amostra ainda é pequena.

**Presença no índice = voto nominal**, não lista de eventos. Quem integra mais comissões teria mais reuniões para “pontuar” presença; isso fica no perfil, fora da fórmula.

### O que o número não diz

- Se o projeto é bom, urgente ou inútil.
- Salário, gabinete completo ou emendas parlamentares.
- Taxa de falta (a Câmara registra presença, não ausência).
- Alinhamento político: o voto conta como participação, não como Sim/Não.

---

## O que o site faz

| Tela | Para quê |
| --- | --- |
| **Ranking** | Lista filtrável por nome, UF e partido, com score e gráfico custo × produtividade (já em taxa de 30 dias). |
| **Perfil** | CEAP por categoria e por mês, votos nominais, proposições recentes, z-scores. |
| **Comparar** | Dois mandatos, a mesma régua: busca + UF + partido, depois lado a lado. |
| **Metodologia** | A fórmula, os limites e o porquê de não usar razão com denominador perto de zero. |

Fonte: [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/).

---

## Como rodar

É preciso ter o [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado.

```bash
docker compose up --build
```

Na primeira subida o backend baixa os arquivos oficiais de 2026 (CEAP, proposições, presenças, votos) e consulta discursos e datas de mandato na API. Leva alguns minutos. Acompanhe:

```bash
docker compose logs -f backend
```

Quando terminar:

- Interface: [http://localhost:5173](http://localhost:5173)
- API (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)

Para recarregar os dados do zero:

```bash
docker compose down -v
docker compose up --build
```

---

## Arquitetura

```
frontend/     SPA React + Vite + Recharts
backend/      FastAPI, pandas, requests
              PostgreSQL 16 (Docker)
```

O ETL usa os CSVs anuais da Câmara (a API de despesas de 2026 veio vazia) e agrega no Postgres. A SPA consome `/api/ranking`, `/api/deputados/{id}`, `/api/comparar` e `/api/stats`.

Ano padrão: **2026**.
