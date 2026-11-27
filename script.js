document.querySelectorAll("button").forEach((button) => {
  button.addEventListener("click", () => {
    const name = button.getAttribute("aria-label") || button.textContent.trim();
    console.log(name);

    if (button.dataset.screen) {
      document.querySelector(".menu").hidden = true;
      document.getElementById(`${button.dataset.screen}-screen`).hidden = false;
    } else if (button.classList.contains("screen-back")) {
      document.querySelector(".screen:not([hidden])").hidden = true;
      document.querySelector(".menu").hidden = false;
    }
  });
});
