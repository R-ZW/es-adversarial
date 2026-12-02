"""Ponto de entrada da bilheteria no Streamlit."""

from pathlib import Path

import streamlit as st

from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteCatalogRepository,
)
from scalper_obliterator_3000.presentation.events_view import (
    show_catalog,
    show_event_management,
)


def main() -> None:
    """Configure a bilheteria e abra a área escolhida."""
    st.set_page_config(page_title="ScalperObliterator3000")
    st.title("ScalperObliterator3000")

    repository_root = Path(__file__).resolve().parents[1]
    database_path = repository_root / "tmp" / "ticketing.sqlite3"
    repository = SQLiteCatalogRepository(database_path)
    repository.initialize()
    sales_service = SalesService(repository)

    active_view = st.sidebar.radio("Área", ("Catálogo", "Administração"))
    if active_view == "Catálogo":
        show_catalog(sales_service)
    else:
        show_event_management(sales_service)


if __name__ == "__main__":
    main()
