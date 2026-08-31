from __future__ import annotations

import logging
import time
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from unidecode import unidecode

from app.config import settings

log = logging.getLogger(__name__)

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "IndiceCB/1.0 (projeto civico de dados abertos)",
}
CACHE_DIR = Path("data/cache")


def normalize_name(value: str | None) -> str:
    if not value:
        return ""
    cleaned = unidecode(str(value)).upper()
    return " ".join(cleaned.split())


class CamaraClient:
    def __init__(self, timeout: int = 60) -> None:
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.timeout = timeout
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def get_json(self, url: str, params: dict | None = None, retries: int = 4) -> Any:
        last_error: Exception | None = None
        for attempt in range(retries):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                if response.status_code == 429:
                    time.sleep(2 ** attempt)
                    continue
                response.raise_for_status()
                return response.json()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Falha ao consultar {url}: {last_error}")

    def paginate(self, path: str, params: dict | None = None, itens: int = 100) -> list[dict]:
        url = f"{settings.camara_base_url}{path}"
        query = dict(params or {})
        query["itens"] = itens
        query["pagina"] = 1
        rows: list[dict] = []
        while True:
            payload = self.get_json(url, query)
            dados = payload.get("dados") or []
            rows.extend(dados)
            links = {item.get("rel"): item.get("href") for item in payload.get("links") or []}
            if "next" not in links or not dados:
                break
            query["pagina"] += 1
        return rows

    def download_file(self, url: str, dest: Path) -> Path:
        if dest.exists() and dest.stat().st_size > 0:
            log.info("Cache hit: %s", dest.name)
            return dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with self.session.get(url, timeout=180, stream=True, headers={"Accept": "*/*"}) as response:
            response.raise_for_status()
            with tmp.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        handle.write(chunk)
        tmp.replace(dest)
        return dest

    def deputados_legislatura(self, legislatura: int = 57) -> list[dict]:
        return self.paginate("/deputados", {"idLegislatura": legislatura, "ordem": "ASC", "ordenarPor": "nome"})

    def deputado_detalhe(self, deputado_id: int) -> dict:
        payload = self.get_json(f"{settings.camara_base_url}/deputados/{deputado_id}")
        return payload.get("dados") or {}

    def discursos(self, deputado_id: int, ano: int) -> list[dict]:
        return self.paginate(
            f"/deputados/{deputado_id}/discursos",
            {
                "dataInicio": f"{ano}-01-01",
                "dataFim": f"{ano}-12-31",
                "ordenarPor": "dataHoraInicio",
                "ordem": "ASC",
            },
        )

    def load_ceap(self, ano: int) -> pd.DataFrame:
        zip_path = self.download_file(
            f"https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip",
            CACHE_DIR / f"Ano-{ano}.csv.zip",
        )
        with zipfile.ZipFile(zip_path) as archive:
            name = archive.namelist()[0]
            with archive.open(name) as handle:
                return pd.read_csv(handle, sep=";", dtype=str, encoding="utf-8-sig", low_memory=False)

    def load_csv(self, url: str, filename: str) -> pd.DataFrame:
        path = self.download_file(url, CACHE_DIR / filename)
        return pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig", low_memory=False)
