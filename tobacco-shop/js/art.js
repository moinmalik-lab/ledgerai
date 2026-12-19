/* Product illustrations drawn in SVG, so the shop looks finished before
   real photos are added. To use a real photo for a product, set
   `image: "images/your-photo.jpg"` on it in products.js. */
(function () {
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let uid = 0;

  function shade(hex, amt) {
    const n = parseInt(hex.replace("#", ""), 16);
    let r = (n >> 16) + amt, g = ((n >> 8) & 255) + amt, b = (n & 255) + amt;
    r = Math.max(0, Math.min(255, r)); g = Math.max(0, Math.min(255, g)); b = Math.max(0, Math.min(255, b));
    return "#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }

  const shadow = '<ellipse cx="100" cy="182" rx="52" ry="7" fill="#000" opacity=".35"/>';

  const draw = {
    cigarettes(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 25)}"/><stop offset="1" stop-color="${shade(c, -35)}"/></linearGradient></defs>
        ${shadow}
        <g>
          <rect x="74" y="18" width="11" height="34" rx="2" fill="#f3ede2"/><rect x="74" y="18" width="11" height="13" rx="2" fill="#d49a52"/>
          <rect x="89" y="10" width="11" height="42" rx="2" fill="#f3ede2"/><rect x="89" y="10" width="11" height="13" rx="2" fill="#d49a52"/>
          <rect x="104" y="22" width="11" height="30" rx="2" fill="#f3ede2"/><rect x="104" y="22" width="11" height="13" rx="2" fill="#d49a52"/>
        </g>
        <rect x="56" y="44" width="88" height="134" rx="7" fill="#f6f1e8"/>
        <rect x="56" y="44" width="88" height="134" rx="7" fill="url(#p${id})" opacity=".0"/>
        <path d="M56 51a7 7 0 0 1 7-7h74a7 7 0 0 1 7 7v37H56z" fill="url(#p${id})"/>
        <path d="M56 88h88l-44 22z" fill="url(#p${id})"/>
        <rect x="56" y="44" width="88" height="5" fill="#000" opacity=".12"/>
        <text x="100" y="140" text-anchor="middle" font-family="Playfair Display, Georgia, serif" font-weight="700" font-size="${label.length > 9 ? 13 : 16}" fill="${shade(c, -20)}">${esc(label)}</text>
        <rect x="68" y="150" width="64" height="2" fill="${c}" opacity=".5"/>
        <rect x="62" y="158" width="76" height="14" rx="2" fill="#111" opacity=".85"/>
        <text x="100" y="168" text-anchor="middle" font-family="Inter, Arial" font-size="6.5" font-weight="700" fill="#fff" letter-spacing=".5">SMOKING KILLS</text>
        <rect x="140" y="44" width="4" height="134" fill="#000" opacity=".08"/>`;
    },
    vapes(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 45)}"/><stop offset=".55" stop-color="${c}"/><stop offset="1" stop-color="${shade(c, -55)}"/></linearGradient></defs>
        ${shadow}
        <rect x="86" y="18" width="28" height="36" rx="11" fill="#1a1a1f"/>
        <rect x="90" y="22" width="6" height="26" rx="3" fill="#fff" opacity=".18"/>
        <rect x="70" y="44" width="60" height="134" rx="26" fill="url(#p${id})"/>
        <rect x="80" y="56" width="40" height="40" rx="12" fill="#0c0c10" opacity=".55"/>
        <rect x="84" y="62" width="32" height="20" rx="7" fill="${shade(c, 60)}" opacity=".55"/>
        <rect x="88" y="116" width="24" height="10" rx="5" fill="#0c0c10" opacity=".7"/>
        <circle cx="100" cy="121" r="2.6" fill="#7df9ff"/>
        <rect x="76" y="54" width="7" height="110" rx="3.5" fill="#fff" opacity=".16"/>
        <text x="100" y="150" text-anchor="middle" font-family="Inter, Arial" font-weight="700" font-size="9" fill="#fff" opacity=".85" letter-spacing="1">${esc(label.toUpperCase())}</text>`;
    },
    eliquids(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 40)}"/><stop offset="1" stop-color="${shade(c, -40)}"/></linearGradient></defs>
        ${shadow}
        <rect x="82" y="16" width="36" height="34" rx="6" fill="#18181b"/>
        <g stroke="#2c2c31" stroke-width="2">${[22, 28, 34, 40].map((y) => `<line x1="84" x2="116" y1="${y}" y2="${y}"/>`).join("")}</g>
        <rect x="88" y="48" width="24" height="16" fill="#26262b"/>
        <path d="M68 78a16 16 0 0 1 16-16h32a16 16 0 0 1 16 16v88a12 12 0 0 1-12 12H80a12 12 0 0 1-12-12z" fill="url(#p${id})" opacity=".95"/>
        <rect x="74" y="98" width="52" height="56" rx="5" fill="#fffaf2"/>
        <text x="100" y="118" text-anchor="middle" font-family="Playfair Display, Georgia, serif" font-weight="700" font-size="11" fill="${shade(c, -50)}">${esc(label)}</text>
        <rect x="84" y="126" width="32" height="2" fill="${c}"/>
        <text x="100" y="142" text-anchor="middle" font-family="Inter, Arial" font-weight="600" font-size="7" fill="#555">E-LIQUID</text>
        <rect x="74" y="68" width="6" height="96" rx="3" fill="#fff" opacity=".22"/>`;
    },
    pods(c, label, id) {
      const pod = (x, r) => `
        <g transform="rotate(${r} ${x + 18} 110)">
          <rect x="${x + 8}" y="40" width="20" height="26" rx="8" fill="#1a1a1f"/>
          <rect x="${x}" y="60" width="36" height="100" rx="12" fill="url(#p${id})" opacity=".92"/>
          <rect x="${x + 6}" y="78" width="24" height="58" rx="8" fill="#fff" opacity=".18"/>
          <rect x="${x + 6}" y="150" width="24" height="10" rx="3" fill="#222"/>
        </g>`;
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 50)}"/><stop offset="1" stop-color="${shade(c, -40)}"/></linearGradient></defs>
        ${shadow}${pod(58, -10)}${pod(106, 8)}
        <circle cx="100" cy="170" r="0"/>`;
    },
    cigars(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${shade(c, 35)}"/><stop offset=".5" stop-color="${c}"/><stop offset="1" stop-color="${shade(c, -45)}"/></linearGradient></defs>
        ${shadow}
        <g transform="rotate(-32 100 100)">
          <rect x="10" y="86" width="180" height="28" rx="14" fill="url(#p${id})"/>
          <g stroke="#000" stroke-opacity=".12" stroke-width="1.2">${[40, 62, 84, 106, 128, 150].map((x) => `<path d="M${x} 86q6 14 0 28"/>`).join("")}</g>
          <rect x="150" y="84" width="22" height="32" rx="3" fill="#c9a227"/>
          <rect x="150" y="93" width="22" height="14" fill="#9b1b1b"/>
          <circle cx="161" cy="100" r="4" fill="#f2d27a"/>
          <rect x="10" y="86" width="18" height="28" rx="14" fill="#9e9a94"/>
          <rect x="22" y="86" width="8" height="28" fill="#ff7a2f" opacity=".75"/>
          <rect x="30" y="90" width="150" height="5" rx="2.5" fill="#fff" opacity=".12"/>
        </g>
        <path d="M44 120c-6-12 6-16 0-28s4-18 2-26" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="3" stroke-linecap="round"/>`;
    },
    papers(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 30)}"/><stop offset="1" stop-color="${shade(c, -30)}"/></linearGradient></defs>
        ${shadow}
        <rect x="60" y="34" width="70" height="40" rx="2" fill="#f5efe2" transform="rotate(-8 95 54)"/>
        <rect x="48" y="58" width="104" height="120" rx="6" fill="url(#p${id})"/>
        <path d="M48 64a6 6 0 0 1 6-6h92a6 6 0 0 1 6 6v26H48z" fill="#000" opacity=".18"/>
        <rect x="48" y="90" width="104" height="3" fill="#000" opacity=".2"/>
        <text x="100" y="132" text-anchor="middle" font-family="Playfair Display, Georgia, serif" font-weight="800" font-size="${label.length > 6 ? 18 : 26}" fill="#fff" opacity=".92">${esc(label)}</text>
        <text x="100" y="152" text-anchor="middle" font-family="Inter, Arial" font-weight="600" font-size="8" fill="#fff" opacity=".7" letter-spacing="2">ROLLING PAPERS</text>`;
    },
    accessories(c, label, id) {
      return `
        <defs><linearGradient id="p${id}" x1="0" x2="1"><stop offset="0" stop-color="${shade(c, 55)}"/><stop offset=".5" stop-color="${c}"/><stop offset="1" stop-color="${shade(c, -45)}"/></linearGradient>
        <radialGradient id="f${id}" cx=".5" cy=".7" r=".6"><stop offset="0" stop-color="#fff6b0"/><stop offset=".45" stop-color="#ffb43b"/><stop offset="1" stop-color="#ff5a1f" stop-opacity="0"/></radialGradient></defs>
        ${shadow}
        <path class="flame" d="M100 14c10 14 16 22 16 32a16 16 0 0 1-32 0c0-8 6-12 8-20 2 6 4 8 6 8 0-8 0-12 2-20z" fill="url(#f${id})"/>
        <rect x="80" y="54" width="40" height="34" rx="4" fill="#cfd3d6"/>
        <g fill="#8a9095">${[86, 94, 102, 110].map((x) => [62, 70, 78].map((y) => `<circle cx="${x + 2}" cy="${y}" r="2"/>`).join("")).join("")}</g>
        <rect x="70" y="86" width="60" height="92" rx="9" fill="url(#p${id})"/>
        <rect x="70" y="86" width="60" height="8" fill="#000" opacity=".18"/>
        <rect x="77" y="100" width="7" height="70" rx="3.5" fill="#fff" opacity=".2"/>`;
    }
  };

  window.productArt = function (p, opts = {}) {
    if (p.image) return `<img src="${esc(p.image)}" alt="${esc(p.name)}" loading="lazy">`;
    const fn = draw[p.cat] || draw.accessories;
    const label = opts.label || (p.brand && p.brand !== "Assorted" ? (p.brand === "PTC" ? p.name : p.brand) : p.name.split(" ")[0]);
    const id = ++uid;
    return `<svg viewBox="0 0 200 200" role="img" aria-label="${esc(p.name)}">${fn(p.color || "#b9792a", label, id)}</svg>`;
  };

  window.categoryArt = function (catId) {
    const sample = {
      cigarettes: { cat: "cigarettes", color: "#c8102e", brand: "Premium", name: "Premium" },
      vapes: { cat: "vapes", color: "#6c5ce7", brand: "Pod", name: "Pod" },
      eliquids: { cat: "eliquids", color: "#fd79a8", brand: "Nic Salt", name: "Nic Salt" },
      pods: { cat: "pods", color: "#0984e3", brand: "Pods", name: "Pods" },
      cigars: { cat: "cigars", color: "#6d4c41", brand: "Cigar", name: "Cigar" },
      papers: { cat: "papers", color: "#b08d57", brand: "Kings", name: "Kings" },
      accessories: { cat: "accessories", color: "#9e9e9e", brand: "Lighter", name: "Lighter" }
    }[catId];
    return window.productArt(sample);
  };
})();
