/* =========================================================
   Africa Services Mission — scripts partagés
   L'en-tête, le pied de page et tous les contenus sont rendus
   par Wagtail ; ce fichier ne gère que les comportements :
   - menu mobile, animations au défilement, compteurs, barres
   - filtres, formulaires (contact, engagement, newsletter)
   - sélecteur de don (impacts lus depuis #donate-impacts)
   ========================================================= */

/* ---------- Init ---------- */
document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) window.lucide.createIcons({ attrs: { "stroke-width": 1.8 } });

  initHeader();
  initReveal();
  initCounters();
  initFilters();
  initSubnav();
  initForms();
  initDonate();
});

function initHeader() {
  const header = document.getElementById("site-header");
  const toggle = document.querySelector(".menu-toggle");
  const drawer = document.getElementById("drawer");
  const fab = document.getElementById("fab-donate");
  const hideFab = false;

  const onScroll = () => {
    const y = window.scrollY;
    header && header.classList.toggle("is-scrolled", y > 10);
    fab && !hideFab && fab.classList.toggle("is-visible", y > 600);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  if (toggle && drawer) {
    const setOpen = (open) => {
      document.body.classList.toggle("nav-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu");
      drawer.setAttribute("aria-hidden", String(!open));
    };
    toggle.addEventListener("click", () => setOpen(!document.body.classList.contains("nav-open")));
    drawer.addEventListener("click", (e) => e.target.closest("a") && setOpen(false));
    document.addEventListener("keydown", (e) => e.key === "Escape" && setOpen(false));
    window.addEventListener("resize", () => window.innerWidth > 1024 && setOpen(false));
  }
}

function initReveal() {
  const els = document.querySelectorAll(".reveal, .progress__bar");
  if (!("IntersectionObserver" in window)) {
    els.forEach((el) => el.classList.add("is-in"));
    fillBars(document);
    return;
  }
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-in");
        if (entry.target.classList.contains("progress__bar")) fillBar(entry.target);
        io.unobserve(entry.target);
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
  );
  els.forEach((el) => io.observe(el));
}
function fillBar(bar) {
  const i = bar.querySelector("i");
  if (i) i.style.width = (bar.dataset.value || 0) + "%";
}
function fillBars(root) {
  root.querySelectorAll(".progress__bar").forEach(fillBar);
}

function initCounters() {
  const nums = document.querySelectorAll("[data-count]");
  if (!nums.length) return;
  const run = (el) => {
    const target = parseFloat(el.dataset.count);
    const prefix = el.dataset.prefix || "";
    const suffix = el.dataset.suffix || "";
    const dur = 1600;
    const t0 = performance.now();
    const fmt = (v) => Math.round(v).toLocaleString("fr-FR");
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / dur);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = prefix + fmt(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) {
    nums.forEach((el) => (el.textContent = (el.dataset.prefix || "") + Number(el.dataset.count).toLocaleString("fr-FR") + (el.dataset.suffix || "")));
    return;
  }
  const io = new IntersectionObserver(
    (entries) => entries.forEach((e) => { if (e.isIntersecting) { run(e.target); io.unobserve(e.target); } }),
    { threshold: 0.5 }
  );
  nums.forEach((el) => io.observe(el));
}

/* Filtres génériques : <div data-filters="groupe"> + items [data-filter-item][data-cat] */
function initFilters() {
  document.querySelectorAll("[data-filters]").forEach((bar) => {
    const group = bar.dataset.filters;
    const items = document.querySelectorAll(`[data-filter-group="${group}"] [data-filter-item]`);
    bar.querySelectorAll(".filter").forEach((btn) => {
      const cat = btn.dataset.cat;
      const count = cat === "all" ? items.length : [...items].filter((i) => i.dataset.cat.split(" ").includes(cat)).length;
      const badge = btn.querySelector(".count");
      if (badge) badge.textContent = count;
      btn.addEventListener("click", () => {
        bar.querySelectorAll(".filter").forEach((b) => { b.classList.remove("is-active"); b.setAttribute("aria-pressed", "false"); });
        btn.classList.add("is-active");
        btn.setAttribute("aria-pressed", "true");
        items.forEach((it) => {
          const show = cat === "all" || it.dataset.cat.split(" ").includes(cat);
          it.classList.toggle("is-hidden", !show);
        });
        fillBars(document);
      });
    });
  });
}

/* Sous-navigation : surligne la section visible */
function initSubnav() {
  const links = document.querySelectorAll(".subnav a[href^='#']");
  if (!links.length || !("IntersectionObserver" in window)) return;
  const map = new Map();
  links.forEach((a) => { const s = document.querySelector(a.getAttribute("href")); if (s) map.set(s, a); });
  const io = new IntersectionObserver(
    (entries) => entries.forEach((e) => {
      if (e.isIntersecting) {
        links.forEach((l) => l.classList.remove("is-active"));
        const a = map.get(e.target);
        a.classList.add("is-active");
        a.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
      }
    }),
    { rootMargin: "-45% 0px -50% 0px" }
  );
  map.forEach((_, s) => io.observe(s));
}

/* Formulaires : validation côté client.
   - [data-server] : formulaires Wagtail (contact, engagement), envoyés
     normalement au serveur une fois valides ;
   - [data-newsletter] : inscription envoyée en arrière-plan. */
function csrfToken() {
  const input = document.querySelector("input[name=csrfmiddlewaretoken]");
  return input ? input.value : "";
}

function initForms() {
  document.querySelectorAll("form[data-validate]").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      let ok = true;
      form.querySelectorAll("[required]").forEach((input) => {
        const field = input.closest(".field");
        const valid = input.type === "checkbox" ? input.checked : input.checkValidity() && input.value.trim() !== "";
        if (field) field.classList.toggle("has-error", !valid);
        if (!valid) ok = false;
      });
      if (!ok) {
        e.preventDefault();
        form.querySelector(".has-error input, .has-error textarea, .has-error select, input[type=checkbox][required]:not(:checked)")?.focus();
        return;
      }
      if (form.hasAttribute("data-server")) return; // envoi classique

      e.preventDefault();
      const success = form.querySelector(".form-success") || form.parentElement.querySelector(".form-success");
      const endpoint = form.dataset.endpoint || (form.hasAttribute("data-newsletter") ? document.body.dataset.newsletterUrl : "");
      const btn = form.querySelector("[type=submit]");
      if (btn) { btn.disabled = true; btn.dataset.label = btn.innerHTML; btn.textContent = "Envoi…"; }
      try {
        if (endpoint) {
          const res = await fetch(endpoint, {
            method: "POST",
            body: new FormData(form),
            headers: { Accept: "application/json", "X-CSRFToken": csrfToken() },
            credentials: "same-origin",
          });
          if (!res.ok) throw new Error(String(res.status));
        }
        form.reset();
        success && success.classList.add("is-visible");
      } catch (err) {
        alert("L'envoi a échoué. Merci de réessayer ou de nous écrire directement.");
      } finally {
        if (btn) { btn.disabled = false; btn.innerHTML = btn.dataset.label; }
      }
    });
    form.querySelectorAll("input, textarea, select").forEach((i) =>
      i.addEventListener("input", () => i.closest(".field")?.classList.remove("has-error"))
    );
  });
}

/* Sélecteur de don */
function initDonate() {
  const box = document.querySelector("[data-donate]");
  if (!box) return;
  const dataEl = document.getElementById("donate-impacts");
  const impacts = dataEl ? JSON.parse(dataEl.textContent) : {};
  if (!Object.keys(impacts).length) return;
  const amountBtns = box.querySelectorAll(".amount");
  const custom = box.querySelector("#custom-amount");
  const note = box.querySelector("[data-impact]");
  const total = box.querySelector("[data-total]");
  const freqBtns = box.querySelectorAll(".seg button");
  let amount = Number(box.dataset.default) || Number(Object.keys(impacts)[0]);
  let freq = "once";

  const render = () => {
    const keys = Object.keys(impacts).map(Number).sort((a, b) => a - b);
    const best = keys.filter((k) => k <= amount).pop() || keys[0];
    note.textContent = (amount >= keys[0] ? `${amount} $ ` : "") + (freq === "monthly" ? "chaque mois : " : ": ") + impacts[best].charAt(0).toLowerCase() + impacts[best].slice(1);
    total.textContent = `Donner ${amount || 0} $${freq === "monthly" ? " / mois" : ""}`;
  };
  amountBtns.forEach((b) =>
    b.addEventListener("click", () => {
      amountBtns.forEach((x) => x.classList.remove("is-active"));
      b.classList.add("is-active");
      amount = Number(b.dataset.amount);
      custom.value = "";
      render();
    })
  );
  custom.addEventListener("input", () => {
    amountBtns.forEach((x) => x.classList.remove("is-active"));
    amount = Math.max(0, Math.round(Number(custom.value) || 0));
    render();
  });
  freqBtns.forEach((b) =>
    b.addEventListener("click", () => {
      freqBtns.forEach((x) => { x.classList.remove("is-active"); x.setAttribute("aria-pressed", "false"); });
      b.classList.add("is-active");
      b.setAttribute("aria-pressed", "true");
      freq = b.dataset.freq;
      render();
    })
  );
  render();
}
