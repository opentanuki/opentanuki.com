(() => {
  const example = document.querySelector(".home-code");
  const button = example.querySelector("button");
  const status = example.querySelector('[role="status"]');
  const code = example.querySelector("code");
  let reset;
  button.hidden = false;
  button.addEventListener("click", async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
      status.textContent = "Python example copied";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = "Code selected";
      status.textContent = "Use the copy command to copy the selected code.";
    }
    reset = setTimeout(() => {
      button.textContent = "Copy code";
      status.textContent = "";
    }, 2000);
  });
})();
