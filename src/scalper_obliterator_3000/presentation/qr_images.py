"""Geração da imagem do QR apresentado pelo titular."""

from io import BytesIO

import qrcode


def render_qr(code: str) -> bytes:
    """Gere uma imagem PNG a partir do código assinado."""
    image = qrcode.make(code)
    with BytesIO() as output:
        image.save(output, format="PNG")
        return output.getvalue()
