/* Carte des zones d'intervention (Leaflet + OpenStreetMap).
   Les zones se modifient dans l'admin : Contenus du site > Zones de la carte. */
const ZONES = (() => {
  const el = document.getElementById("zones-data");
  try { return el ? JSON.parse(el.textContent) : []; } catch (e) { return []; }
})();

document.addEventListener("DOMContentLoaded", () => {
  const el = document.getElementById("zones-map");
  const list = document.getElementById("zone-list");
  if (!el || !list || !ZONES.length) return;

  list.innerHTML = ZONES.map(
    (z, i) => `<button class="zone" data-i="${i}"><span class="zone__dot"></span><span><strong>${z.name}</strong><small>${z.city}</small></span><span class="zone__num">${z.people}</span></button>`
  ).join("");

  if (!window.L) {
    el.innerHTML = '<p style="padding:24px">La carte n\'a pas pu être chargée.</p>';
    return;
  }

  const map = L.map(el, { scrollWheelZoom: false });
  map.fitBounds(ZONES.map((z) => [z.lat, z.lng]), { padding: [60, 60], maxZoom: 7 });
  // Les serveurs de tuiles OpenStreetMap exigent l'en-tête Referer (règlement d'usage) :
  // sans lui, ils renvoient une image « Access blocked ».
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    referrerPolicy: "strict-origin-when-cross-origin",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);

  const icon = L.divIcon({
    className: "",
    html: '<span style="display:block;width:18px;height:18px;border-radius:50%;background:#f26a1b;border:3px solid #fff;box-shadow:0 0 0 6px rgba(242,106,27,.25),0 4px 10px rgba(0,0,0,.3)"></span>',
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });

  const markers = ZONES.map((z) =>
    L.marker([z.lat, z.lng], { icon })
      .addTo(map)
      .bindPopup(`<strong style="font-size:15px">${z.name}</strong><br>${z.city}<br><b style="color:#d9560c">${z.people}</b> bénéficiaires<br><small>${z.focus}</small>`)
  );

  list.querySelectorAll(".zone").forEach((btn) =>
    btn.addEventListener("click", () => {
      const i = Number(btn.dataset.i);
      list.querySelectorAll(".zone").forEach((b) => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      map.flyTo([ZONES[i].lat, ZONES[i].lng], 8, { duration: 0.8 });
      markers[i].openPopup();
    })
  );
});
