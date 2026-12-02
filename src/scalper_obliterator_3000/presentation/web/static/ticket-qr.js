const presentation = document.querySelector("#ticket-qr");
const qrImage = document.querySelector("#qr-image");
const qrStatus = document.querySelector("#qr-status");
const qrText = document.querySelector("#qr-text");
const pollInterval = presentation.dataset.mode === "demo" ? 1500 : 4000;
let requestController;
let refreshTimer;
let expiryTimer;

function hideCode() {
    qrImage.hidden = true;
    qrImage.removeAttribute("src");
    if (qrText) qrText.textContent = "";
}

async function refreshCode() {
    if (document.hidden) return;
    requestController?.abort();
    clearTimeout(refreshTimer);
    requestController = new AbortController();
    const { signal } = requestController;
    const startedAt = performance.now();
    let nextRefresh = pollInterval;

    try {
        const response = await fetch(presentation.dataset.statusUrl, {
            cache: "no-store",
            signal,
        });
        if (signal.aborted) return;
        if ([401, 403, 404].includes(response.status)) {
            clearTimeout(expiryTimer);
            hideCode();
            qrStatus.textContent = "QR indisponível. Confira sua conta em Meus ingressos.";
            return;
        }
        if (!response.ok) throw new Error("Falha ao consultar a carteira.");
        const current = await response.json();
        if (signal.aborted) return;

        clearTimeout(expiryTimer);
        if (qrStatus.textContent !== current.message) {
            qrStatus.textContent = current.message;
        }
        const remaining = current.valid_for_ms - (performance.now() - startedAt);
        if (current.image && (qrText || remaining > 0)) {
            const source = `data:image/png;base64,${current.image}`;
            if (qrImage.getAttribute("src") !== source) qrImage.src = source;
            qrImage.hidden = false;
            if (qrText) {
                if (qrText.textContent !== current.code) {
                    qrText.textContent = current.code;
                }
            } else {
                expiryTimer = setTimeout(() => {
                    hideCode();
                    qrStatus.textContent = "Atualizando o QR de entrada.";
                }, remaining);
                nextRefresh = Math.min(pollInterval, remaining + 30);
            }
        } else {
            hideCode();
            if (current.image) {
                qrStatus.textContent = "Atualizando o QR de entrada.";
                nextRefresh = 100;
            }
        }
    } catch (error) {
        if (signal.aborted) return;
        clearTimeout(expiryTimer);
        hideCode();
        qrStatus.textContent = "Falha ao atualizar o QR. Tentando novamente.";
    }

    refreshTimer = setTimeout(refreshCode, nextRefresh);
}

function pausePresentation() {
    requestController?.abort();
    clearTimeout(refreshTimer);
    clearTimeout(expiryTimer);
    hideCode();
}

document.addEventListener("visibilitychange", () => {
    if (document.hidden) pausePresentation();
    else refreshCode();
});
window.addEventListener("pagehide", pausePresentation);
window.addEventListener("pageshow", (event) => {
    if (event.persisted) refreshCode();
});
refreshCode();
