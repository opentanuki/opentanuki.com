// The link covers the card. A separate button copies the Python call without navigating.
(() => {
  const section = document.querySelector("#circuits, .ac-panel");
  if (!section) return;
  const status = section.querySelector('[role="status"]');
  for (const button of section.querySelectorAll(".ac-python button, .ac-command button")) {
    const code = button.previousElementSibling;
    button.hidden = false;
    let timer;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        status.textContent = "Copied";
        button.classList.add("copied");
        clearTimeout(timer);
        timer = setTimeout(() => {
          button.classList.remove("copied");
          status.textContent = "";
        }, 1600);
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        status.textContent = "Text selected. Use your device’s copy command.";
      }
    });
  }
})();
