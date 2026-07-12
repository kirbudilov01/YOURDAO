const stepButtons = [...document.querySelectorAll("[data-screen]")];
const screens = [...document.querySelectorAll("[data-panel]")];
const resultTabs = [...document.querySelectorAll("[data-result]")];
const resultPanels = [...document.querySelectorAll("[data-result-panel]")];
const startBtn = document.querySelector("#startBtn");
const progressBar = document.querySelector("#progressBar");
const progressText = document.querySelector("#progressText");
const scanTitle = document.querySelector("#scanTitle");
const scanSubtitle = document.querySelector("#scanSubtitle");
const daoCards = [...document.querySelectorAll(".dao-card")];

const stages = [
  ["Собираю источники", "Telegram, Instagram, YouTube, сайты и файлы складываются в одну карту.", "water"],
  ["Выделяю голос", "Система смотрит, как человек формулирует, где энергия и где повторяются темы.", "fire"],
  ["Ищу возможности", "Из материалов достаются продуктовые ветки, аудитории и контент-углы.", "wood"],
  ["Собираю форму", "Профиль превращается в офферы, цену, стратегию и следующий шаг.", "metal"],
];

function showScreen(name) {
  stepButtons.forEach((button) => button.classList.toggle("active", button.dataset.screen === name));
  screens.forEach((screen) => screen.classList.toggle("active", screen.dataset.panel === name));
}

function showResult(name) {
  resultTabs.forEach((button) => button.classList.toggle("active", button.dataset.result === name));
  resultPanels.forEach((panel) => panel.classList.toggle("active", panel.dataset.resultPanel === name));
}

stepButtons.forEach((button) => button.addEventListener("click", () => showScreen(button.dataset.screen)));
resultTabs.forEach((button) => button.addEventListener("click", () => showResult(button.dataset.result)));

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => chip.classList.toggle("active"));
});

startBtn?.addEventListener("click", () => {
  showScreen("scan");
  let tick = 0;
  const timer = window.setInterval(() => {
    tick += 1;
    const progress = Math.min(100, tick * 5);
    const stage = stages[Math.min(stages.length - 1, Math.floor(progress / 26))];
    progressBar.style.width = `${progress}%`;
    progressText.textContent = `${progress}%`;
    scanTitle.textContent = stage[0];
    scanSubtitle.textContent = stage[1];
    daoCards.forEach((card) => card.classList.toggle("active", card.classList.contains(stage[2])));
    if (progress >= 100) {
      window.clearInterval(timer);
      window.setTimeout(() => showScreen("result"), 450);
    }
  }, 150);
});
