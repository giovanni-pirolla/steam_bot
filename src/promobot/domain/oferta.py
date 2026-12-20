from pydantic import BaseModel, ConfigDict, Field, model_validator
from datetime import datetime, timezone
from typing import Annotated


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


Centavos = Annotated[int, Field(ge=0)]


class Oferta(BaseModel):
    model_config = ConfigDict(frozen=True)
    
    loja: str
    id_externo: str
    nome: str
    preco_original_centavos: Centavos
    preco_final_centavos: Centavos
    desconto_percentual: int = Field(ge=0, le=100)
    moeda: str = Field(min_length=3, max_length=3)
    link: str = Field(pattern=r'^https?://')
    imagem_url: str | None = Field(default=None, pattern=r'^https?://')
    alterado_em: datetime = Field(default_factory=agora_utc)
    
    
    @model_validator(mode="after")
    def preco_final_nao_excede_original(self):
        if self.preco_final_centavos > self.preco_original_centavos:
            raise ValueError("preço final maior que o original")
        return self