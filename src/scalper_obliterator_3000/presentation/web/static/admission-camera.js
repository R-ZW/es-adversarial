const form = document.querySelector("#admission-form");
const presenter = document.querySelector("#presenter");
const button = document.querySelector("#toggle-camera");
const video = document.querySelector("#camera-preview");
const statusMessage = document.querySelector("#camera-status");
const canvas = document.createElement("canvas");
const pixels = canvas.getContext("2d", { willReadFrequently: true });
const ticketFormat = /^v1\.[0-9a-f]{32}\.-?\d{1,12}\.[0-9a-f]{64}$/;
let cameraRequest;
let cameraStream;
let scanTimer;

function closeCamera(message) {
    cameraRequest = undefined;
    clearInterval(scanTimer);
    cameraStream?.getTracks().forEach((track) => track.stop());
    cameraStream = undefined;
    video.srcObject = null;
    video.hidden = true;
    button.textContent = "Abrir câmera";
    statusMessage.textContent = message;
}

function scanFrame() {
    if (video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) return;
    const scale = Math.min(1, 720 / Math.max(video.videoWidth, video.videoHeight));
    const width = Math.round(video.videoWidth * scale);
    const height = Math.round(video.videoHeight * scale);
    if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
    }
    pixels.drawImage(video, 0, 0, width, height);
    const frame = pixels.getImageData(0, 0, width, height);
    const result = window.jsQR(frame.data, width, height, {
        inversionAttempts: "dontInvert",
    });
    if (!result) return;
    if (!ticketFormat.test(result.data)) {
        statusMessage.textContent = "Aponte para um QR de ingresso da bilheteria.";
        return;
    }
    closeCamera("QR lido. Validando entrada…");
    document.querySelector("#admission-code").value = result.data;
    form.requestSubmit();
}

async function openCamera() {
    if (!presenter.reportValidity()) return;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
        statusMessage.textContent = "Use localhost neste computador ou HTTPS com certificado confiável.";
        return;
    }
    if (!pixels || typeof window.jsQR !== "function") {
        statusMessage.textContent = "O leitor de QR não está disponível. Recarregue a página.";
        return;
    }

    const request = {};
    cameraRequest = request;
    button.textContent = "Fechar câmera";
    statusMessage.textContent = "Aguardando permissão para usar a câmera.";
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 } },
        });
        if (cameraRequest !== request) {
            stream.getTracks().forEach((track) => track.stop());
            return;
        }
        cameraStream = stream;
        video.srcObject = stream;
        video.hidden = false;
        await video.play();
        if (cameraRequest !== request) return;
        statusMessage.textContent = "Aponte a câmera para o QR vigente na carteira.";
        scanTimer = setInterval(scanFrame, 180);
    } catch (error) {
        if (cameraRequest !== request) return;
        const message = error.name === "NotAllowedError"
            ? "Permita o acesso à câmera nas configurações do navegador."
            : "Não foi possível abrir a câmera. Confira se ela está disponível.";
        closeCamera(message);
    }
}

function stopReading() {
    if (cameraRequest) closeCamera("Câmera fechada.");
}

button.addEventListener("click", () => {
    if (cameraRequest) stopReading();
    else openCamera();
});
presenter.addEventListener("change", stopReading);
window.addEventListener("pagehide", stopReading);
document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopReading();
});
