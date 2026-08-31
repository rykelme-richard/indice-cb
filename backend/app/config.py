from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://deputados:deputados@localhost:5432/deputados"
    ano: int = 2026
    etl_on_start: bool = True
    camara_base_url: str = "https://dadosabertos.camara.leg.br/api/v2"
    cors_origins: str = "http://localhost:5173,http://localhost:80,http://localhost"

    # Escolha de design — não é um peso “oficial” da Câmara.
    peso_proposicoes: float = 2.0
    peso_votos: float = 1.0
    peso_discursos: float = 0.5
    dias_flag_parcial: int = 120
    winsor_pct: float = 0.02
    janela_dias: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
