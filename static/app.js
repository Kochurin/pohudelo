(() => {
  const fmt = (x, d = 1) => x.toFixed(d).replace(/\.0+$/, "").replace(".", ",");

  // поиск и категории на витрине
  const q = document.getElementById("q");
  if (q) {
    const cards = [...document.querySelectorAll("[data-search]")];
    const chips = [...document.querySelectorAll("[data-cat-button]")];
    const empty = document.getElementById("empty"), count = document.getElementById("count");
    const norm = (s) => s.toLowerCase().replace(/ё/g, "е").replace(/[«»"]/g, "");
    let cat = "";
    const apply = () => {
      const words = norm(q.value).split(/\s+/).filter(Boolean);
      let shown = 0;
      for (const c of cards) {
        const ok = (!cat || c.dataset.cat === cat) && words.every((w) => norm(c.dataset.search).includes(w));
        c.hidden = !ok;
        if (ok) shown++;
      }
      empty.hidden = shown > 0;
      count.textContent = shown;
    };
    q.addEventListener("input", apply);
    q.form.addEventListener("submit", (e) => { e.preventDefault(); q.blur(); document.getElementById("vitrina").scrollIntoView(); });
    for (const b of chips) b.addEventListener("click", () => {
      cat = b.dataset.catButton;
      chips.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      apply();
    });
    const initial = new URLSearchParams(location.search).get("q");
    if (initial) { q.value = initial; apply(); }
  }

  // калькулятор
  const form = document.getElementById("calc");
  if (form) {
    const out = document.getElementById("result");
    const line = (text, cls) => { const p = document.createElement("p"); p.textContent = text; if (cls) p.className = cls; return p; };
    const render = () => {
      const r = Pohudelo.calc(Object.fromEntries(new FormData(form)));
      out.replaceChildren();
      if (!r) { out.append(line("Введите старый и новый вес", "hint")); return; }
      if (r.lessPct === 0) out.append(line("Вес не изменился", "big"));
      else if (r.lessPct < 0) out.append(line(`Стало больше на ${fmt(-r.lessPct)}%`, "big"));
      else {
        out.append(line(`Стало меньше на ${fmt(r.lessPct)}%`, "big"));
        if (!r.price) out.append(line(`При той же цене на полке цена за 100 г выросла бы на ${fmt(r.samePricePct)}%`));
      }
      if (r.price) {
        const c = r.price.changePct;
        out.append(line(`За 100 г было ${fmt(r.price.perBefore, 2)} ₽, стало ${fmt(r.price.perAfter, 2)} ₽`));
        out.append(line(c > 0.05 ? `Цена за 100 г выросла на ${fmt(c)}%` : c < -0.05 ? `Цена за 100 г снизилась на ${fmt(-c)}%` : "Цена за 100 г не изменилась"));
      }
    };
    form.addEventListener("input", render);
    form.addEventListener("submit", (e) => e.preventDefault());
    render();
  }

  // поделиться
  for (const b of document.querySelectorAll("[data-share]")) b.addEventListener("click", async () => {
    const data = { title: document.title, text: b.dataset.share, url: location.href };
    try {
      if (navigator.share) await navigator.share(data);
      else { await navigator.clipboard.writeText(`${data.text} ${data.url}`); b.textContent = "Ссылка скопирована"; }
    } catch (e) { /* человек закрыл окно */ }
  });
})();
