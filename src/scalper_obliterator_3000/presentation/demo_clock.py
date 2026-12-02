"""Relógio compartilhado pela instância local de demonstração."""

from dataclasses import dataclass
from datetime import datetime, timedelta

import streamlit as st

from ..application.sales import SalesService
from ..domain.admissions import QR_ROTATION_SECONDS, admission_window
from ..domain.policies import utc_now


@dataclass
class DemoClock:
    """Horário controlado para percorrer a janela de entrada."""

    current: datetime

    def now(self) -> datetime:
        """Retorne o horário selecionado na demonstração."""
        return self.current

    def set_time(self, target: datetime) -> None:
        """Posicione o relógio em um instante da demonstração."""
        self.current = target

    def advance_rotation(self) -> None:
        """Avance um intervalo completo de rotação do QR."""
        self.current += timedelta(seconds=QR_ROTATION_SECONDS)


@st.cache_resource
def get_demo_clock() -> DemoClock:
    """Compartilhe o relógio entre sessões da mesma instância."""
    return DemoClock(current=utc_now())


def show_demo_clock(clock: DemoClock, sales_service: SalesService) -> None:
    """Exiba os controles de tempo da demonstração."""
    with st.sidebar.expander("Relógio de demonstração"):
        current = clock.now().astimezone()
        st.caption(f"Hora simulada · {current:%d/%m/%Y %H:%M:%S}")
        entries = sales_service.list_events()
        if not entries:
            st.info("Cadastre um evento para demonstrar a janela do QR.")
            return

        event_times = {
            entry.event.id: entry.event.starts_at for entry in entries
        }
        labels = {
            entry.event.id: (
                f"{entry.event.name} · {entry.event.starts_at:%d/%m %H:%M}"
            )
            for entry in entries
        }
        event_id = st.selectbox(
            "Evento de referência",
            options=list(labels),
            format_func=labels.__getitem__,
        )
        opens_at, closes_at = admission_window(event_times[event_id])
        st.button(
            "Antes da liberação",
            on_click=clock.set_time,
            args=(opens_at - timedelta(seconds=1),),
        )
        st.button(
            "Abrir janela do QR", on_click=clock.set_time, args=(opens_at,),
        )
        st.button(
            f"Avançar {QR_ROTATION_SECONDS} segundos",
            on_click=clock.advance_rotation,
        )
        st.button(
            "Encerrar janela do QR",
            on_click=clock.set_time,
            args=(closes_at,),
        )
