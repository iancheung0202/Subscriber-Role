const track = (event) => navigator.sendBeacon("/event", JSON.stringify({ page: location.pathname, ...event }));
track({ referrer: document.referrer });
document.addEventListener("click", (event) => {
  const used = event.target.closest("a[href], summary");
  if (used) track({ link: used.getAttribute("href") || used.textContent, place: used.closest("header, footer")?.localName });
});

if (location.search) history.replaceState(null, "", location.pathname);

const search = document.querySelector(".search");
const input = search.querySelector("input");
const results = search.querySelector("ul");
let pages;

input.addEventListener("input", async () => {
  pages ??= await (await fetch("/docs/search.json")).json();
  const words = input.value.toLowerCase().trim();
  const inTitle = (page) => page.title.toLowerCase().includes(words);
  const found = pages.filter((page) => inTitle(page) || page.text.toLowerCase().includes(words));
  found.sort((a, b) => inTitle(b) - inTitle(a));
  results.hidden = !words;
  results.innerHTML = found.map((page) => `<li><a href="${page.path}">${page.title}</a></li>`).join("") || "<li>No pages found</li>";
});
input.addEventListener("change", () => track({ link: "Search docs", place: "header" }));
search.addEventListener("submit", (event) => {
  event.preventDefault();
  results.querySelector("a")?.click();
});
document.addEventListener("click", (event) => {
  if (!search.contains(event.target)) results.hidden = true;
});

const counts = document.querySelectorAll("[data-count]");
if (counts.length)
  setInterval(async () => {
    const latest = await (await fetch("/counts.json")).json();
    counts.forEach((count) => (count.textContent = latest[count.dataset.count].toLocaleString("en-US")));
  }, 30000);
