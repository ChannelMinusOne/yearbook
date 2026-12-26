"use strict";
// Sorts the class. The faces walk to their new places.
const list = document.querySelector(".class"), buttons = [...document.querySelectorAll(".sort button")], byName = [...list.children];

function sort(key, walk) {
  const before = new Map(byName.map(x => [x, x.getBoundingClientRect()]));
  const way = key === "fixed" ? 1 : -1;     // the fewest bugs first, but the biggest smile
  const order = key === "name" ? byName : [...byName].sort((a, b) => way * (a.dataset[key] - b.dataset[key]) || b.dataset.smile - a.dataset.smile);
  list.append(...order);
  list.classList.toggle("scores", key === "fixed");
  document.querySelector(".found").hidden = key !== "fixed";
  for (const b of buttons) b.setAttribute("aria-pressed", b.dataset.by === key);
  if (!walk || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (const x of order) {
    const a = before.get(x), b = x.getBoundingClientRect();
    x.animate([{ transform: `translate(${a.left - b.left}px, ${a.top - b.top}px)` }, { transform: "none" }], { duration: 700, easing: "cubic-bezier(.3, 0, .2, 1)" });
  }
}

for (const b of buttons) b.onclick = () => sort(b.dataset.by, true);
const start = new URLSearchParams(location.search).get("sort");
if (buttons.some(b => b.dataset.by === start)) sort(start, false);
