"""Modèles Pydantic v2 pour une année calendaire fiscale (vue mensuelle agrégée)."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class FiscalEvent(BaseModel):
    """Une échéance affichée dans le calendrier (à partir d'un jour donné)."""

    model_config = {"frozen": True}

    year: int = Field(ge=1990, le=2100)
    month: int = Field(ge=1, le=12, description="Mois civil de la page (1–12).")
    start_day: int = Field(ge=1, le=31, description="Jour 'à partir du' indiqué sur la page.")
    title: str = Field(min_length=1)
    description: str
    segment: str = Field(default="professionnel", description="Libellé du badge (ex. professionnel).")
    source_url: str = Field(min_length=1)

    @field_validator("title", "description", mode="before")
    @classmethod
    def strip_text(cls, v: object) -> str:
        if v is None:
            return ""
        return str(v).strip()


class FiscalMonth(BaseModel):
    """Tous les événements d'un mois pour l'URL `/professionnel/calendrier-fiscal/YYYY-MM`."""

    model_config = {"frozen": True}

    year: int = Field(ge=1990, le=2100)
    month: int = Field(ge=1, le=12)
    label: str = Field(min_length=1, description="Libellé affiché (#mois_calendrier), ex. 'Avril 2026'.")
    page_url: str = Field(min_length=1)
    events: list[FiscalEvent] = Field(default_factory=list)

    @field_validator("label", mode="before")
    @classmethod
    def strip_label(cls, v: object) -> str:
        return str(v).strip() if v is not None else ""


class FiscalYear(BaseModel):
    """Les 12 mois d'une année (janvier → décembre), chacun issu d'une page dédiée."""

    model_config = {"frozen": True}

    year: int = Field(ge=1990, le=2100)
    months: list[FiscalMonth] = Field(default_factory=list)

    def all_events(self) -> list[FiscalEvent]:
        """Liste plate de tous les événements de l'année, dans l'ordre des mois puis du DOM."""
        return [ev for m in sorted(self.months, key=lambda x: x.month) for ev in m.events]
