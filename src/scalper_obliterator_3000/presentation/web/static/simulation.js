const form = document.querySelector("#advance-round");
const button = form.querySelector('button[type="submit"]');
const label = button.textContent;
form.addEventListener("submit", () => {
    button.disabled = true;
    button.textContent = "Processando rodada…";
});
window.addEventListener("pageshow", () => {
    button.disabled = false;
    button.textContent = label;
});
