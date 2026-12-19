/* ==========================================================
   The Tobacco Shop — storefront app (no build step needed)
   All visible text lives in js/i18n.js (English + Urdu).
   ========================================================== */
(function () {
  "use strict";
  const S = window.SHOP, CATS = window.CATEGORIES, PRODUCTS = window.PRODUCTS, L = window.I18N;
  const t = (k, v) => L.t(k, v);
  const P = (obj, f) => L.pick(obj, f);
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const app = $("#app");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const money = (n) => t("money", { currency: S.currency, n: Number(n).toLocaleString("en-PK") });
  const byId = (id) => PRODUCTS.find((p) => p.id === id);
  const cat = (id) => CATS.find((c) => c.id === id) || {};
  const catName = (id) => P(cat(id), "name") || "";
  const shopName = () => P(S, "name");
  const city = () => P(S.delivery.local, "city");
  const waLink = (text) => `https://wa.me/${S.whatsapp}${text ? "?text=" + encodeURIComponent(text) : ""}`;
  const telLink = () => "tel:" + S.phone.replace(/[^\d+]/g, "");
  const arrow = () => t("arrow");

  /* ---------- Icons ---------- */
  const I = {
    truck: '<svg viewBox="0 0 24 24"><path d="M3 6h11v10H3zM14 9h4l3 3v4h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>',
    cash: '<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9v.01M18 15v.01"/></svg>',
    shield: '<svg viewBox="0 0 24 24"><path d="M12 3 4.5 6v5.5c0 4.5 3.2 8.3 7.5 9.5 4.3-1.2 7.5-5 7.5-9.5V6z"/><path d="m8.8 12 2.2 2.2 4.3-4.4"/></svg>',
    clock: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    bag: '<svg viewBox="0 0 24 24"><path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    chat: '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H8l-4 4z"/><path d="M8 10h8M8 13h5"/></svg>',
    wallet: '<svg viewBox="0 0 24 24"><path d="M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a1 1 0 0 1-1-1z"/><path d="M4 7V6a2 2 0 0 1 2-2h10v3"/><circle cx="16" cy="13.5" r="1.3"/></svg>',
    pin: '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
    phone: '<svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
    box: '<svg viewBox="0 0 24 24"><path d="M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    wa: '<svg viewBox="0 0 32 32"><path fill="currentColor" d="M16 3a13 13 0 0 0-11.2 19.6L3 29l6.6-1.7A13 13 0 1 0 16 3Zm0 23.7c-2 0-4-.6-5.7-1.6l-.4-.2-3.9 1 1-3.8-.2-.4A10.7 10.7 0 1 1 16 26.7Zm5.9-8c-.3-.2-1.9-1-2.2-1-.3-.2-.5-.2-.7.1l-1 1.3c-.2.2-.4.2-.7.1a8.8 8.8 0 0 1-4.3-3.8c-.3-.6.3-.5 1-1.7.1-.2 0-.4 0-.6l-1-2.4c-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.6 0-.9.4-.3.3-1.1 1.1-1.1 2.7s1.2 3.1 1.3 3.4c.2.2 2.3 3.5 5.5 4.9 2 .9 2.8 1 3.9.8.6-.1 1.9-.8 2.1-1.5.3-.7.3-1.3.2-1.5l-.8-.3Z"/></svg>',
    fb: '<svg viewBox="0 0 24 24"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H7v4h3v8h4v-8h3l1-4h-4V8z"/></svg>',
    ig: '<svg viewBox="0 0 24 24"><path d="M7 3h10a4 4 0 0 1 4 4v10a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V7a4 4 0 0 1 4-4zm5 5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm5.5-1.5a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/></svg>',
    tt: '<svg viewBox="0 0 24 24"><path d="M14 3h3a5 5 0 0 0 4 4v3a8 8 0 0 1-4-1.2V15a6 6 0 1 1-6-6v3.2a2.8 2.8 0 1 0 3 2.8z"/></svg>'
  };

  /* ---------- Storage ---------- */
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } }
  };
  let cart = store.get("ts_cart", []);
  const saveCart = () => { store.set("ts_cart", cart); updateCartUI(); };

  const optPrice = (p, optLabel) => {
    const o = (p.options || []).find((x) => x.label === optLabel);
    return o && o.price != null ? o.price : p.price;
  };
  const lines = () => cart.map((l) => ({ ...l, p: byId(l.id) })).filter((l) => l.p);
  const subtotal = () => lines().reduce((s, l) => s + optPrice(l.p, l.opt) * l.qty, 0);
  const count = () => cart.reduce((s, l) => s + l.qty, 0);

  function addToCart(id, opt, qty = 1, quiet) {
    const p = byId(id); if (!p || p.stock === false) return;
    opt = opt || (p.options ? p.options[0].label : "");
    const key = id + "|" + opt;
    const found = cart.find((l) => l.key === key);
    if (found) found.qty += qty; else cart.push({ key, id, opt, qty });
    saveCart();
    if (quiet) return;
    toast(`${t("toast.added", { name: esc(p.name) })} &nbsp;<a href="#/cart" data-open-cart>${t("toast.view")}</a>`);
    ["#cartCount", "#tabCount"].forEach((s) => { const el = $(s); el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump"); });
  }
  function setQty(key, qty) {
    const l = cart.find((x) => x.key === key); if (!l) return;
    l.qty = Math.max(0, Math.min(99, qty));
    if (!l.qty) cart = cart.filter((x) => x.key !== key);
    saveCart();
  }

  /* ---------- Delivery ---------- */
  function deliveryFor(mode, sub) {
    const d = mode === "nationwide" ? S.delivery.nationwide : S.delivery.local;
    return sub >= d.freeAbove || sub === 0 ? 0 : d.fee;
  }

  /* ---------- Payment / status labels ---------- */
  const PAY_METHODS = ["easypaisa", "jazzcash", "bank"];
  const payLabel = (k) => (PAY_METHODS.includes(k) || k === "cod" ? t("pay." + k) : k === "online" ? "Easypaisa / JazzCash / Bank" : k);
  const statusLabel = (s) => (s === "awaiting" ? t("status.awaiting") : s === "sent" || /^Sent/.test(s || "") ? t("status.sent") : s);
  // Account details for a payment method, from config.js (empty fields are skipped)
  function payRows(k) {
    const a = (S.payment || {})[k] || {};
    const rows = k === "bank"
      ? [["pay.bankName", a.name], ["pay.title", a.title], ["pay.number", a.account], ["pay.iban", a.iban]]
      : [["pay.number", a.number], ["pay.title", a.title]];
    return rows.filter(([, v]) => v);
  }
  function payDetailsHTML(k) {
    const rows = payRows(k);
    if (!rows.some(([lbl]) => lbl === "pay.number" || lbl === "pay.iban")) return `<small>${t("pay.later")}</small>`;
    return `<dl class="acct">${rows.map(([lbl, v]) => `<div><dt>${t(lbl)}</dt><dd><span class="ltr">${esc(v)}</span>${lbl === "pay.number" || lbl === "pay.iban" ? ` <button type="button" class="copy" data-copy="${esc(v)}">${t("copy")}</button>` : ""}</dd></div>`).join("")}</dl>`;
  }

  /* ---------- Toast ---------- */
  let toastT;
  function toast(html) {
    const el = $("#toast"); el.innerHTML = html; el.classList.add("show");
    clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("show"), 2600);
  }

  /* ---------- Shared bits ---------- */
  const badge = (b) => (b ? `<span class="badge badge--${esc(b)}">${esc(t("badge." + b))}</span>` : "");

  function card(p) {
    const oos = p.stock === false;
    const hasFrom = p.options && p.options.some((o) => o.price);
    return `
      <article class="card" style="--c:${p.color}">
        <a href="#/product/${p.id}" class="card__media" aria-label="${esc(p.name)}">
          ${badge(p.badge)}
          ${oos ? `<span class="badge badge--oos">${t("oos")}</span>` : ""}
          ${productArt(p)}
        </a>
        <div class="card__body">
          <span class="card__brand">${esc(p.brand)}</span>
          <a href="#/product/${p.id}" class="card__name">${esc(p.name)}</a>
          <div class="card__row">
            <span class="price">${hasFrom ? t("from", { price: money(p.price) }) : money(p.price)}${p.old ? `<s>${money(p.old)}</s>` : ""}</span>
            <button class="add-btn" data-add="${p.id}" ${oos ? "disabled" : ""} aria-label="${esc(t("add.aria", { name: p.name }))}">${I.plus}</button>
          </div>
        </div>
      </article>`;
  }

  function lineHTML(l) {
    return `
      <div class="line">
        <div class="line__img">${productArt(l.p)}</div>
        <div>
          <div class="line__name">${esc(l.p.name)}</div>
          ${l.opt ? `<div class="line__opt">${esc(L.opt(l.opt))}</div>` : ""}
          <div class="qty qty--sm" style="margin-top:8px">
            <button data-qty="${esc(l.key)}" data-d="-1" aria-label="${t("qty.dec")}">−</button><span>${l.qty}</span><button data-qty="${esc(l.key)}" data-d="1" aria-label="${t("qty.inc")}">+</button>
          </div>
        </div>
        <div class="line__right">
          <b>${money(optPrice(l.p, l.opt) * l.qty)}</b>
          <button class="line__remove" data-remove="${esc(l.key)}">${t("remove")}</button>
        </div>
      </div>`;
  }

  function totalsHTML(mode = "local") {
    const sub = subtotal(), d = mode === "nationwide" ? S.delivery.nationwide : S.delivery.local;
    const fee = deliveryFor(mode, sub), left = d.freeAbove - sub;
    return `
      <p class="note">${left > 0 ? t("totals.more", { amt: money(left) }) : t("totals.unlocked")}</p>
      <div class="progress"><i style="width:${Math.min(100, (sub / d.freeAbove) * 100)}%"></i></div>
      <div class="totals">
        <div><span class="muted">${t("totals.subtotal")}</span><span>${money(sub)}</span></div>
        <div><span class="muted">${t("totals.delivery")} (${mode === "nationwide" ? t("totals.courier") : esc(city())})</span><span>${fee ? money(fee) : t("free")}</span></div>
        <div class="grand"><span>${t("totals.total")}</span><span>${money(sub + fee)}</span></div>
      </div>`;
  }

  function emptyCartHTML() {
    return `<div class="empty">${I.bag}<h3>${t("cart.empty")}</h3><p>${t("cart.emptyText")}</p><a class="btn btn--gold" href="#/shop" data-close-drawer>${t("cart.start")}</a></div>`;
  }

  /* ---------- Cart drawer ---------- */
  function renderDrawer() {
    const ls = lines();
    $("#drawerBody").innerHTML = ls.length ? ls.map(lineHTML).join("") : emptyCartHTML();
    $("#drawerFoot").innerHTML = ls.length ? `${totalsHTML()}<a href="#/checkout" class="btn btn--gold btn--block" data-close-drawer>${t("cart.checkout")}</a>` : "";
    $("#drawerFoot").hidden = !ls.length;
  }
  function openDrawer() {
    renderDrawer();
    $("#drawerBackdrop").hidden = false;
    $("#drawer").classList.add("open"); $("#drawer").setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
  }
  function closeDrawer() {
    $("#drawer").classList.remove("open"); $("#drawer").setAttribute("aria-hidden", "true");
    $("#drawerBackdrop").hidden = true; document.body.style.overflow = "";
  }
  function updateCartUI() {
    const n = count();
    ["#cartCount", "#tabCount"].forEach((s) => { const el = $(s); el.textContent = n; el.hidden = !n; });
    if ($("#drawer").classList.contains("open")) renderDrawer();
    if (route.name === "cart") renderCartPage();
    if (route.name === "checkout") refreshCheckoutSummary();
  }

  /* ---------- Views ---------- */
  function viewHome() {
    const best = PRODUCTS.filter((p) => p.badge === "Bestseller" || p.badge === "Sale").slice(0, 8);
    const loc = S.delivery.local, nat = S.delivery.nationwide;
    const pick = (id) => byId(id) || PRODUCTS[0];
    const c = esc(city()), name = esc(shopName()), eta = esc(P(loc, "eta")), natEta = esc(P(nat, "eta"));
    const hours = esc(P(S, "hours")), address = esc(P(S, "address"));
    const place = esc(P(S, "address").split(/[,،]/)[0]);
    const areas = L.pickList(loc, "areas"), cities = L.pickList(nat, "cities");
    return `
    <section class="hero">
      <div class="container hero__grid">
        <div class="reveal">
          <span class="eyebrow"><span class="dot"></span>${t("hero.eyebrow", { city: c })}</span>
          <h1>${t("hero.title")}</h1>
          <p class="hero__lead">${t("hero.lead", { name, city: c })}</p>
          <div class="hero__cta">
            <a href="#/shop" class="btn btn--gold">${I.bag} ${t("hero.shop")}</a>
            <a href="${waLink(t("wa.hello"))}" target="_blank" rel="noopener" class="btn btn--ghost">${I.wa} ${t("hero.wa")}</a>
          </div>
          <div class="trust">
            <div>${I.truck}<span><b>${t("trust.1a")}</b>${t("trust.1b")}</span></div>
            <div>${I.wallet}<span><b>${t("trust.2a")}</b>${t("trust.2b")}</span></div>
            <div>${I.shield}<span><b>${t("trust.3a")}</b>${t("trust.3b")}</span></div>
          </div>
        </div>
        <div class="hero__visual" aria-hidden="true">
          <div class="hero__ring"></div><div class="hero__ring hero__ring--2"></div><div class="hero__glow"></div>
          <div class="smoke" style="left:42%"><span></span><span></span><span></span></div>
          <div class="float float--b">${productArt(pick("c-marlboro-red"))}</div>
          <div class="float float--c">${productArt(pick("e-salt-30"))}</div>
          <div class="float float--a">${productArt(pick("v-xros4"))}</div>
          <div class="float float--d">${productArt(pick("a-zippo"))}</div>
          <div class="float float--e">${productArt(pick("r-raw"))}</div>
        </div>
      </div>
    </section>

    <section class="section" id="categories">
      <div class="container">
        <div class="section__head reveal">
          <div><span class="kicker">${t("cats.kicker")}</span><h2>${t("cats.title")}</h2><p>${t("cats.text", { place })}</p></div>
          <a href="#/shop" class="btn btn--ghost btn--sm">${t("cats.all")} ${arrow()}</a>
        </div>
        <div class="cats reveal">
          ${CATS.map((k) => `<a class="cat" href="#/shop/${k.id}"><div class="cat__art">${categoryArt(k.id)}</div><h3>${esc(P(k, "name"))}</h3><p>${esc(P(k, "blurb"))}</p></a>`).join("")}
        </div>
      </div>
    </section>

    <section class="section section--alt">
      <div class="container">
        <div class="section__head reveal">
          <div><span class="kicker">${t("best.kicker")}</span><h2>${t("best.title", { city: c })}</h2></div>
          <a href="#/shop" class="btn btn--ghost btn--sm">${t("best.all")} ${arrow()}</a>
        </div>
        <div class="grid reveal">${best.map(card).join("")}</div>
      </div>
    </section>

    <section class="section" id="how">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">${t("how.kicker")}</span><h2>${t("how.title")}</h2><p>${t("how.text")}</p></div></div>
        <div class="steps reveal">
          <div class="step"><div class="step__icon">${I.bag}</div><h3>${t("how.1t")}</h3><p>${t("how.1p")}</p></div>
          <div class="step"><div class="step__icon">${I.chat}</div><h3>${t("how.2t")}</h3><p>${t("how.2p", { city: c })}</p></div>
          <div class="step"><div class="step__icon">${I.wallet}</div><h3>${t("how.3t")}</h3><p>${t("how.3p")}</p></div>
          <div class="step"><div class="step__icon">${I.truck}</div><h3>${t("how.4t")}</h3><p>${t("how.4p", { age: S.minAge })}</p></div>
        </div>
      </div>
    </section>

    <section class="section section--alt" id="delivery">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">${t("del.kicker")}</span><h2>${t("del.title")}</h2></div></div>
        <div class="delivery reveal">
          <div class="panel">
            <span class="tag">${t("del.live")}</span>
            <h3>${t("del.localTitle", { city: c })}</h3>
            <p class="muted">${t("del.localText", { eta })}</p>
            <div class="chips">${areas.map((a) => `<span class="chip chip--on">${esc(a)}</span>`).join("")}<span class="chip">${t("del.more")}</span></div>
            <div class="facts">
              <div class="fact"><b>${money(loc.fee)}</b><span>${t("del.fee")}</span></div>
              <div class="fact"><b>${money(loc.freeAbove)}+</b><span>${t("del.free")}</span></div>
              <div class="fact"><b>${t("del.prepaid")}</b><span>${t("del.prepaidText")}</span></div>
            </div>
          </div>
          <div class="panel panel--pk">
            <span class="tag">${nat.enabled ? t("del.live") : t("del.soon")}</span>
            <h3>${t("del.pkTitle")}</h3>
            <p class="muted">${nat.enabled ? t("del.pkOn", { eta: natEta }) : t("del.pkOff")}</p>
            <div class="chips">${cities.slice(0, 10).map((x) => `<span class="chip${nat.enabled ? " chip--on" : ""}">${esc(x)}</span>`).join("")}</div>
            ${nat.enabled ? "" : `<a class="btn btn--wa btn--sm" target="_blank" rel="noopener" href="${waLink(t("del.notifyMsg"))}">${I.wa} ${t("del.notify")}</a>`}
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">${t("why.kicker", { name })}</span><h2>${t("why.title")}</h2></div></div>
        <div class="features reveal">
          <div class="feature">${I.shield}<h3>${t("why.1t")}</h3><p>${t("why.1p")}</p></div>
          <div class="feature">${I.clock}<h3>${t("why.2t")}</h3><p>${t("why.2p", { city: c, hours })}</p></div>
          <div class="feature">${I.lock}<h3>${t("why.3t")}</h3><p>${t("why.3p")}</p></div>
          <div class="feature">${I.chat}<h3>${t("why.4t")}</h3><p>${t("why.4p")}</p></div>
        </div>
      </div>
    </section>

    <section class="section section--alt" id="contact">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">${t("visit.kicker")}</span><h2>${t("visit.title")}</h2><p>${t("visit.text")}</p></div></div>
        <div class="visit reveal">
          <div class="visit__photo">
            ${S.shopPhoto ? `<img src="${esc(S.shopPhoto)}" alt="${esc(t("visit.photoAlt", { name: shopName(), city: city() }))}" loading="eager">` : ""}
            <div class="visit__caption"><b>${name}</b><span class="muted">${address}</span></div>
          </div>
          <div class="panel">
            <ul class="info-list">
              <li>${I.pin}<div><b>${t("visit.address")}</b><span class="muted">${address}</span></div></li>
              <li>${I.clock}<div><b>${t("visit.hours")}</b><span class="muted">${hours}</span></div></li>
              <li>${I.phone}<div><b>${t("visit.call")}</b><a class="gold ltr" href="${telLink()}">${esc(S.phone)}</a></div></li>
            </ul>
            <div class="hero__cta" style="margin:0 0 20px">
              <a class="btn btn--gold btn--sm" href="${esc(S.mapsLink)}" target="_blank" rel="noopener">${I.pin} ${t("visit.directions")}</a>
              <a class="btn btn--ghost btn--sm" href="${telLink()}">${I.phone} ${t("visit.callBtn")}</a>
            </div>
            <iframe class="map" title="${esc(t("visit.mapTitle", { name: shopName() }))}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="${esc(S.mapsEmbed)}"></iframe>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="faq">
      <div class="container">
        <div class="section__head reveal" style="justify-content:center;text-align:center"><div><span class="kicker">${t("faq.kicker")}</span><h2>${t("faq.title")}</h2></div></div>
        <div class="faq reveal">
          <details><summary>${t("faq.q1")}</summary><p>${t("faq.a1")}</p></details>
          <details><summary>${t("faq.q7")}</summary><p>${t("faq.a7")}</p></details>
          <details><summary>${t("faq.q2")}</summary><p>${t("faq.a2", { city: c, eta: L.lang === "en" ? eta.toLowerCase() : eta })}</p></details>
          <details><summary>${t("faq.q3")}</summary><p>${t("faq.a3", { fee: money(loc.fee), city: c, free: money(loc.freeAbove) })}</p></details>
          <details><summary>${t("faq.q4", { city: c })}</summary><p>${nat.enabled ? t("faq.a4on", { eta: natEta }) : t("faq.a4off")}</p></details>
          <details><summary>${t("faq.q5")}</summary><p>${t("faq.a5", { age: S.minAge })}</p></details>
          <details><summary>${t("faq.q6")}</summary><p>${t("faq.a6")}</p></details>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="appcta reveal">
          <div>
            <span class="kicker">${t("app.kicker")}</span>
            <h2>${t("app.title", { name })}</h2>
            <p>${t("app.text")}</p>
            <div class="hero__cta" style="margin-bottom:0">
              <button class="btn btn--gold" data-install>${I.box} ${t("app.install")}</button>
              <a href="#/shop" class="btn btn--ghost">${t("app.browser")}</a>
            </div>
            <p class="small" id="iosHint" hidden style="margin-top:14px">${t("app.ios")}</p>
          </div>
          <div class="phone" aria-hidden="true">
            <div class="phone__bar">${esc(S.name)}</div>
            <div class="phone__grid">${["c-goldleaf", "v-caliburn-g3", "e-ice", "a-clipper"].map((id) => `<div>${productArt(pick(id))}</div>`).join("")}</div>
            <div class="phone__btn"></div>
          </div>
        </div>
      </div>
    </section>`;
  }

  function viewShop(catId, q) {
    const sort = store.get("ts_sort", "featured");
    const opt = (v) => `<option value="${v}" ${sort === v ? "selected" : ""}>${t("sort." + v)}</option>`;
    return `
      <section class="page-head">
        <div class="container">
          <div class="crumbs"><a href="#/">${t("crumb.home")}</a> / <a href="#/shop">${t("crumb.shop")}</a>${catId ? " / " + esc(catName(catId)) : ""}</div>
          <h1>${q ? t("shop.results", { q: esc(q) }) : catId ? esc(catName(catId)) : t("shop.all")}</h1>
          <p class="muted">${catId ? esc(P(cat(catId), "blurb") || "") : t("shop.allText", { city: esc(city()) })}</p>
        </div>
      </section>
      <section class="container" style="padding-bottom:70px">
        <div class="toolbar">
          <div class="pills" role="tablist">
            <a class="pill ${!catId ? "active" : ""}" href="#/shop">${t("shop.pillAll")}</a>
            ${CATS.map((k) => `<a class="pill ${catId === k.id ? "active" : ""}" href="#/shop/${k.id}">${esc(P(k, "name"))}</a>`).join("")}
          </div>
          <select class="select" id="sortSel" aria-label="${t("sort.label")}">${["featured", "low", "high", "az"].map(opt).join("")}</select>
        </div>
        <div id="shopGrid"></div>
      </section>`;
  }
  function fillShopGrid(catId, q) {
    const sort = store.get("ts_sort", "featured");
    let list = PRODUCTS.filter((p) => !catId || p.cat === catId);
    if (q) {
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      list = list.filter((p) => {
        const c = cat(p.cat);
        const h = `${p.name} ${p.brand} ${c.name} ${c.name_ur || ""} ${p.desc} ${p.desc_ur || ""} ${(p.options || []).map((o) => o.label + " " + (window.OPTION_UR[o.label] || "")).join(" ")}`.toLowerCase();
        return words.every((w) => h.includes(w));
      });
    }
    if (sort === "low") list.sort((a, b) => a.price - b.price);
    if (sort === "high") list.sort((a, b) => b.price - a.price);
    if (sort === "az") list.sort((a, b) => a.name.localeCompare(b.name));
    $("#shopGrid").innerHTML = list.length
      ? `<div class="grid">${list.map(card).join("")}</div>`
      : `<div class="empty">${I.search}<h3>${t("shop.none")}</h3><p>${t("shop.noneText")}</p><a class="btn btn--wa" target="_blank" rel="noopener" href="${waLink(t("shop.askMsg", { q: q || "" }))}">${I.wa} ${t("shop.ask")}</a></div>`;
  }

  function viewProduct(id) {
    const p = byId(id);
    if (!p) return `<div class="container empty"><h3>${t("pd.notFound")}</h3><a class="btn btn--gold" href="#/shop">${t("pd.back")}</a></div>`;
    const related = PRODUCTS.filter((x) => x.cat === p.cat && x.id !== p.id).slice(0, 4);
    const oos = p.stock === false;
    const loc = S.delivery.local;
    return `
      <section class="container">
        <div class="crumbs" style="padding-top:26px"><a href="#/">${t("crumb.home")}</a> / <a href="#/shop/${p.cat}">${esc(catName(p.cat))}</a> / ${esc(p.name)}</div>
        <div class="pd">
          <div class="pd__media" style="--c:${p.color}">${badge(p.badge)}${productArt(p)}</div>
          <div>
            <span class="card__brand">${esc(p.brand)} · ${esc(catName(p.cat))}</span>
            <h1>${esc(p.name)}</h1>
            <div class="price" id="pdPrice">${money(p.price)}</div>
            <p class="muted" style="margin-top:14px">${esc(P(p, "desc"))}</p>
            ${p.options ? `<div class="opt-label">${p.cat === "vapes" ? t("pd.optVapes") : p.cat === "eliquids" ? t("pd.optLiquids") : t("pd.opt")}</div>
              <div class="opts" id="pdOpts">${p.options.map((o, i) => `<button class="opt ${i ? "" : "active"}" data-opt="${esc(o.label)}">${esc(L.opt(o.label))}${o.price && o.price !== p.price ? ` · ${money(o.price)}` : ""}</button>`).join("")}</div>` : ""}
            <div class="opt-label">${t("pd.qty")}</div>
            <div class="qty"><button id="qMinus" aria-label="${t("qty.dec")}">−</button><span id="qVal">1</span><button id="qPlus" aria-label="${t("qty.inc")}">+</button></div>
            <div class="pd__actions">
              <button class="btn btn--gold" id="pdAdd" ${oos ? "disabled" : ""}>${I.bag} ${oos ? t("oos") : t("pd.add")}</button>
              <button class="btn btn--ghost" id="pdBuy" ${oos ? "disabled" : ""}>${t("pd.buy")}</button>
              <a class="btn btn--wa" id="pdWa" target="_blank" rel="noopener" href="#">${I.wa} ${t("pd.ask")}</a>
            </div>
            <div class="pd__perks">
              <div>${I.truck} ${t("pd.perk1", { city: esc(city()), fee: money(loc.fee), free: money(loc.freeAbove) })}</div>
              <div>${I.wallet} ${t("pd.perk2")}</div>
              <div>${I.shield} ${t("pd.perk3")}</div>
            </div>
          </div>
        </div>
        ${related.length ? `<div class="section__head"><h2 style="font-size:1.8rem">${t("pd.related")}</h2></div><div class="grid" style="margin-bottom:70px">${related.map(card).join("")}</div>` : ""}
      </section>`;
  }
  function bindProduct(id) {
    const p = byId(id); if (!p) return;
    let opt = p.options ? p.options[0].label : "", qty = 1;
    const upd = () => {
      $("#qVal").textContent = qty;
      const pr = optPrice(p, opt);
      $("#pdPrice").innerHTML = money(pr * qty) + (p.old && pr === p.price ? `<s>${money(p.old * qty)}</s>` : "");
      $("#pdWa").href = waLink(t("pd.askMsg", { item: p.name + (opt ? " (" + L.opt(opt) + ")" : "") }));
    };
    $$("#pdOpts .opt").forEach((b) => b.addEventListener("click", () => { $$("#pdOpts .opt").forEach((x) => x.classList.remove("active")); b.classList.add("active"); opt = b.dataset.opt; upd(); }));
    $("#qMinus").onclick = () => { qty = Math.max(1, qty - 1); upd(); };
    $("#qPlus").onclick = () => { qty = Math.min(99, qty + 1); upd(); };
    $("#pdAdd").onclick = () => addToCart(p.id, opt, qty);
    $("#pdBuy").onclick = () => { addToCart(p.id, opt, qty, true); location.hash = "#/checkout"; };
    upd();
  }

  function viewCart() {
    return `<section class="page-head"><div class="container"><h1>${t("cart.page")}</h1></div></section><section class="container" style="max-width:720px;padding-bottom:60px" id="cartPage"></section>`;
  }
  function renderCartPage() {
    const el = $("#cartPage"); if (!el) return;
    const ls = lines();
    el.innerHTML = ls.length
      ? `${ls.map(lineHTML).join("")}<div class="panel" style="margin-top:20px">${totalsHTML()}<a href="#/checkout" class="btn btn--gold btn--block">${t("cart.checkout")}</a></div>`
      : emptyCartHTML();
  }

  /* ---------- Checkout ---------- */
  function viewCheckout() {
    if (!lines().length) return `<div class="container">${emptyCartHTML()}</div>`;
    const saved = store.get("ts_customer", {});
    const loc = S.delivery.local, nat = S.delivery.nationwide;
    const areaOpts = [...new Set([...(L.lang === "ur" ? loc.areas_ur || [] : []), ...loc.areas])];
    return `
      <section class="page-head"><div class="container"><div class="crumbs"><a href="#/">${t("crumb.home")}</a> / <a href="#/cart">${t("crumb.cart")}</a> / ${t("co.title")}</div><h1>${t("co.title")}</h1><p class="muted">${t("co.text")}</p></div></section>
      <section class="container checkout">
        <form class="form" id="coForm" novalidate>
          <h3>${t("co.s1")}</h3>
          <div class="radio-cards">
            <label class="radio-card"><input type="radio" name="mode" value="local" checked><div><b>${t("co.local", { city: esc(city()) })}</b><small>${t("co.localSub", { eta: esc(P(loc, "eta")), fee: money(loc.fee), free: money(loc.freeAbove) })}</small></div></label>
            <label class="radio-card ${nat.enabled ? "" : "disabled"}"><input type="radio" name="mode" value="nationwide" ${nat.enabled ? "" : "disabled"}><div><b>${t("co.other")}${nat.enabled ? "" : t("co.soon")}</b><small>${t("co.localSub", { eta: esc(P(nat, "eta")), fee: money(nat.fee), free: money(nat.freeAbove) })}</small></div></label>
          </div>

          <h3>${t("co.s2")}</h3>
          <div class="row2">
            <div class="field"><label for="fName">${t("co.name")}</label><input id="fName" name="name" autocomplete="name" value="${esc(saved.name)}" required><span class="err">${t("co.nameErr")}</span></div>
            <div class="field"><label for="fPhone">${t("co.phone")}</label><input id="fPhone" name="phone" type="tel" dir="ltr" inputmode="tel" autocomplete="tel" placeholder="03XX XXXXXXX" value="${esc(saved.phone)}" required><span class="err">${t("co.phoneErr")}</span></div>
          </div>
          <div class="row2">
            <div class="field" id="cityField"><label for="fCity">${t("co.city")}</label>
              <select id="fCity" name="city"></select><span class="err">${t("co.cityErr")}</span></div>
            <div class="field" id="areaField"><label for="fArea">${t("co.area")}</label>
              <input id="fArea" name="area" list="areaList" placeholder="${esc(t("co.areaPh"))}" value="${esc(saved.area)}" required>
              <datalist id="areaList">${areaOpts.map((a) => `<option value="${esc(a)}">`).join("")}</datalist><span class="err">${t("co.areaErr")}</span></div>
          </div>
          <div class="field"><label for="fAddr">${t("co.addr")}</label><textarea id="fAddr" name="address" placeholder="${esc(t("co.addrPh"))}" required>${esc(saved.address)}</textarea><span class="err">${t("co.addrErr")}</span></div>
          <div class="field"><label for="fNote">${t("co.note")}</label><input id="fNote" name="note" placeholder="${esc(t("co.notePh"))}"></div>

          <h3>${t("co.s3")}</h3>
          <p class="pay-note">${I.wallet}<span>${t("pay.note")}</span></p>
          <div class="radio-cards">
            ${PAY_METHODS.map((k, i) => `<label class="radio-card radio-card--pay"><input type="radio" name="pay" value="${k}" ${i ? "" : "checked"}><div><b>${t("pay." + k)}</b>${payDetailsHTML(k)}</div></label>`).join("")}
          </div>

          <label class="check" id="ageField"><input type="checkbox" id="fAge" required><span>${t("co.age", { age: S.minAge })}</span></label>
          <p class="err" id="ageErr" style="color:var(--danger);display:none;margin:-8px 0 0">${t("co.ageErr")}</p>

          <button class="btn btn--wa btn--block" type="submit" style="padding:1.1em">${I.wa} ${t("co.submit")}</button>
          <p class="small muted" style="margin:-6px 0 0;text-align:center">${t("co.submitNote")}</p>
        </form>
        <aside class="panel summary">
          <h3 class="serif">${t("co.summary")}</h3>
          <div id="coLines"></div>
          <div id="coTotals" style="margin-top:14px"></div>
        </aside>
      </section>`;
  }
  const coMode = () => ($("input[name=mode]:checked") || {}).value || "local";
  function refreshCheckoutSummary() {
    if (!$("#coLines")) return;
    if (!lines().length) { render(); return; }
    $("#coLines").innerHTML = lines().map(lineHTML).join("");
    $("#coTotals").innerHTML = totalsHTML(coMode());
  }
  function fillCities() {
    const sel = $("#fCity"), mode = coMode(), saved = store.get("ts_customer", {});
    const loc = S.delivery.local, nat = S.delivery.nationwide;
    // value = English name (goes into the order), label = current language
    let list;
    if (mode === "nationwide") {
      const names = L.pickList(nat, "cities");
      list = nat.cities.map((c, i) => [c, names[i] || c]).filter(([c]) => c !== loc.city);
    } else list = [[loc.city, city()]];
    sel.innerHTML = (list.length > 1 ? `<option value="">${t("co.citySelect")}</option>` : "") + list.map(([v, lbl]) => `<option value="${esc(v)}" ${saved.city === v ? "selected" : ""}>${esc(lbl)}</option>`).join("");
  }
  function bindCheckout() {
    if (!$("#coForm")) return;
    fillCities(); refreshCheckoutSummary();
    $$("input[name=mode]").forEach((r) => r.addEventListener("change", () => { fillCities(); refreshCheckoutSummary(); }));
    $("#coForm").addEventListener("submit", submitOrder);
    // Clear an error as soon as the customer fixes that field
    $("#coForm").addEventListener("input", (e) => { const fld = e.target.closest(".field"); if (fld) fld.classList.remove("invalid"); });
    $("#fAge").addEventListener("change", () => { if ($("#fAge").checked) $("#ageErr").style.display = "none"; });
  }
  function normPhone(v) {
    let d = v.replace(/\D/g, "");
    if (d.startsWith("92")) d = "0" + d.slice(2);
    if (d.length === 10 && d.startsWith("3")) d = "0" + d;
    return /^03\d{9}$/.test(d) ? d : null;
  }
  function submitOrder(e) {
    e.preventDefault();
    const f = e.target, val = (n) => (f.elements[n].value || "").trim();
    let ok = true;
    const flag = (el, bad) => { el.classList.toggle("invalid", bad); if (bad) ok = false; };
    const phone = normPhone(val("phone"));
    flag($("#fName").closest(".field"), !val("name"));
    flag($("#fPhone").closest(".field"), !phone);
    flag($("#cityField"), !val("city"));
    flag($("#areaField"), !val("area"));
    flag($("#fAddr").closest(".field"), !val("address"));
    const ageOk = $("#fAge").checked; $("#ageErr").style.display = ageOk ? "none" : "block"; if (!ageOk) ok = false;
    if (!ok) { const first = $(".invalid, #ageErr[style*=block]"); first && first.scrollIntoView({ behavior: "smooth", block: "center" }); return; }

    const mode = coMode(), sub = subtotal(), fee = deliveryFor(mode, sub);
    const now = new Date();
    const id = "TS-" + now.toISOString().slice(2, 10).replace(/-/g, "") + "-" + Math.random().toString(36).slice(2, 6).toUpperCase();
    const order = {
      id, date: now.toISOString(), status: "awaiting", lang: L.lang,
      customer: { name: val("name"), phone, city: val("city"), area: val("area"), address: val("address") },
      note: val("note"), pay: f.elements.pay.value, mode,
      items: lines().map((l) => ({ id: l.id, name: l.p.name, opt: l.opt, qty: l.qty, price: optPrice(l.p, l.opt) })),
      subtotal: sub, delivery: fee, total: sub + fee
    };
    store.set("ts_customer", order.customer);
    const orders = store.get("ts_orders", []); orders.unshift(order); store.set("ts_orders", orders.slice(0, 30));

    const url = waLink(orderMessage(order));
    // Optional: also record the order in a Google Sheet (see README)
    if (S.orderWebhook) {
      try { fetch(S.orderWebhook, { method: "POST", mode: "no-cors", headers: { "Content-Type": "text/plain" }, body: JSON.stringify({ ...order, pay: ({ easypaisa: "Easypaisa", jazzcash: "JazzCash", bank: "Bank transfer" }[order.pay] || order.pay) + " (advance)" }) }); } catch { /* ignore */ }
    }
    cart = []; saveCart();
    try { window.open(url, "_blank"); } catch { /* popup blocked */ }
    location.hash = "#/success/" + id;
  }
  function cityLabel(v) {
    const loc = S.delivery.local, nat = S.delivery.nationwide;
    if (v === loc.city) return city();
    const i = nat.cities.indexOf(v), names = L.pickList(nat, "cities");
    return i >= 0 && names[i] ? names[i] : v;
  }
  function orderMessage(o) {
    const out = [];
    out.push(t("msg.title", { name: shopName() }), `${t("msg.no")}: ${o.id}`, "");
    o.items.forEach((it, i) => out.push(`${i + 1}. ${it.name}${it.opt ? " (" + L.opt(it.opt) + ")" : ""} × ${it.qty} = ${money(it.price * it.qty)}`));
    out.push("", `${t("totals.subtotal")}: ${money(o.subtotal)}`, `${t("totals.delivery")}: ${o.delivery ? money(o.delivery) : t("free")}`,
      `*${t("totals.total")}: ${money(o.total)}*`, `${t("msg.payment")}: ${payLabel(o.pay)} (${t("msg.advance")})`, "");
    const sep = L.lang === "ur" ? "، " : ", ";
    out.push(`👤 ${o.customer.name}`, `📞 ${o.customer.phone}`, `📍 ${[o.customer.address, o.customer.area, cityLabel(o.customer.city)].join(sep)}`);
    if (o.note) out.push(`📝 ${o.note}`);
    out.push("", t("msg.screenshot"), t("msg.age", { age: S.minAge }));
    return out.join("\n");
  }

  function viewSuccess(id) {
    const o = store.get("ts_orders", []).find((x) => x.id === id);
    if (!o) return viewOrders();
    return `
      <section class="container success">
        <div class="success__icon">${I.check}</div>
        <h1 style="font-size:2.3rem">${t("ok.thanks", { first: esc(o.customer.name.split(" ")[0]) })}</h1>
        <p class="muted">${t("ok.text", { id: esc(o.id) })}</p>
        <div class="panel paybox">
          <h3 class="serif">${t("ok.payTitle")}</h3>
          <div class="paybox__amt"><span class="muted">${t("ok.amount")}</span><b class="price">${money(o.total)}</b></div>
          <div class="paybox__method"><b>${esc(payLabel(o.pay))}</b>${payDetailsHTML(o.pay)}</div>
          <p class="small">${t("ok.ref", { id: `<span class="ltr">${esc(o.id)}</span>` })}</p>
          <p class="small muted">${t("ok.after")}</p>
          <a class="btn btn--wa btn--block" target="_blank" rel="noopener" href="${waLink(t("ok.shotMsg", { id: o.id, amt: money(o.total) }))}">${I.wa} ${t("ok.shot")}</a>
        </div>
        <div class="panel" style="text-align:start;margin:0 0 26px">
          ${o.items.map((it) => `<div class="totals"><div><span>${esc(it.name)}${it.opt ? ` <span class="muted">(${esc(L.opt(it.opt))})</span>` : ""} × ${it.qty}</span><span>${money(it.price * it.qty)}</span></div></div>`).join("")}
          <div class="totals" style="margin-top:10px"><div><span class="muted">${t("totals.delivery")}</span><span>${o.delivery ? money(o.delivery) : t("free")}</span></div><div class="grand"><span>${t("ok.totalPay", { pay: esc(payLabel(o.pay)) })}</span><span>${money(o.total)}</span></div></div>
        </div>
        <div class="hero__cta" style="justify-content:center">
          <a class="btn btn--ghost" target="_blank" rel="noopener" href="${waLink(orderMessage(o))}">${I.wa} ${t("ok.resend")}</a>
          <a class="btn btn--ghost" href="#/shop">${t("ok.continue")}</a>
        </div>
        <p class="small muted">${t("ok.call")} <a class="gold ltr" href="${telLink()}">${esc(S.phone)}</a></p>
      </section>`;
  }

  function viewOrders() {
    const orders = store.get("ts_orders", []);
    const locale = L.lang === "ur" ? "ur-PK" : "en-PK";
    return `
      <section class="page-head"><div class="container"><h1>${t("orders.title")}</h1><p class="muted">${t("orders.text")}</p></div></section>
      <section class="container" style="max-width:760px;padding-bottom:70px">
        ${orders.length ? orders.map((o) => `
          <div class="order-card">
            <div class="order-card__head"><div><b class="ltr">${esc(o.id)}</b><div class="small muted">${new Date(o.date).toLocaleString(locale, { dateStyle: "medium", timeStyle: "short" })}</div></div><span class="status">${esc(statusLabel(o.status))}</span></div>
            <p class="muted small" style="margin:0 0 12px">${o.items.map((i) => `${esc(i.name)} × ${i.qty}`).join(L.lang === "ur" ? "، " : ", ")}</p>
            <div class="card__row" style="padding:0"><span class="price">${money(o.total)}</span>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button class="btn btn--ghost btn--sm" data-reorder="${esc(o.id)}">${t("orders.again")}</button>
                <a class="btn btn--wa btn--sm" target="_blank" rel="noopener" href="${waLink(t("orders.trackMsg", { id: o.id }))}">${I.wa} ${t("orders.track")}</a>
              </div></div>
          </div>`).join("") : `<div class="empty">${I.box}<h3>${t("orders.none")}</h3><p>${t("orders.noneText")}</p><a class="btn btn--gold" href="#/shop">${t("cart.start")}</a></div>`}
      </section>`;
  }

  /* ---------- Router ---------- */
  let route = { name: "home" };
  function parse() {
    const h = location.hash.replace(/^#\/?/, "");
    const [path, qs] = h.split("?");
    const parts = path.split("/").filter(Boolean);
    const q = new URLSearchParams(qs || "").get("q") || "";
    return { name: parts[0] || "home", arg: parts[1] ? decodeURIComponent(parts[1]) : "", q };
  }
  const sectionRoutes = { delivery: "delivery", contact: "contact", faq: "faq", how: "how" };

  function render(opts = {}) {
    route = parse();
    closeDrawer();
    let html, after = () => {};
    switch (route.name) {
      case "shop": html = viewShop(route.arg, route.q); after = () => { fillShopGrid(route.arg, route.q); $("#sortSel").onchange = (e) => { store.set("ts_sort", e.target.value); fillShopGrid(route.arg, route.q); }; }; break;
      case "product": html = viewProduct(route.arg); after = () => bindProduct(route.arg); break;
      case "cart": html = viewCart(); after = renderCartPage; break;
      case "checkout": html = viewCheckout(); after = bindCheckout; break;
      case "success": html = viewSuccess(route.arg); break;
      case "orders": html = viewOrders(); break;
      default: html = viewHome();
    }
    app.innerHTML = html;
    after();
    const navKey = sectionRoutes[route.name] ? route.name : ["product", "checkout", "success"].includes(route.name) ? "shop" : route.name;
    $$("[data-nav]").forEach((a) => a.classList.toggle("active", a.dataset.nav === navKey));
    const prod = route.name === "product" && byId(route.arg);
    document.title = (prod ? prod.name + " — " : route.name === "shop" ? t("title.shop") + " — " : "") + `${shopName()} ${city()}`;
    if (opts.keepScroll != null) window.scrollTo(0, opts.keepScroll);
    else if (sectionRoutes[route.name]) {
      requestAnimationFrame(() => { const el = document.getElementById(sectionRoutes[route.name]); el && el.scrollIntoView({ behavior: "smooth" }); });
    } else window.scrollTo(0, 0);
    reveal(opts.keepScroll != null);
    updateInstallUI();
  }

  /* ---------- Scroll reveal ---------- */
  let io;
  function reveal(instant) {
    const els = $$(".reveal");
    if (instant || !("IntersectionObserver" in window)) { els.forEach((e) => e.classList.add("in")); return; }
    io = io || new IntersectionObserver((ents) => ents.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { threshold: 0.08, rootMargin: "0px 0px -40px 0px" });
    els.forEach((e) => io.observe(e));
  }

  /* ---------- Install (PWA) ---------- */
  let deferredPrompt = null;
  const isStandalone = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredPrompt = e; updateInstallUI(); });
  function updateInstallUI() { $$("[data-install]").forEach((b) => { b.hidden = isStandalone(); }); }
  async function install() {
    if (deferredPrompt) { deferredPrompt.prompt(); await deferredPrompt.userChoice; deferredPrompt = null; return; }
    if (isIOS) { const h = $("#iosHint"); if (h) h.hidden = false; toast(t("app.iosToast")); return; }
    toast(t("app.androidToast"));
  }

  /* ---------- Language ---------- */
  function switchLang(lang) {
    L.set(lang || (L.lang === "ur" ? "en" : "ur"));
    fillShell();
    render({ keepScroll: window.scrollY });
  }

  /* ---------- Global events ---------- */
  document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-add],[data-qty],[data-remove],[data-open-cart],[data-close-drawer],[data-install],[data-reorder],[data-lang],[data-copy]");
    if (!el) return;
    if (el.dataset.copy) {
      e.preventDefault();
      const done = () => toast(t("copied") + ": <b>" + esc(el.dataset.copy) + "</b>");
      if (navigator.clipboard) navigator.clipboard.writeText(el.dataset.copy).then(done, done); else done();
    }
    else if (el.dataset.add) { e.preventDefault(); addToCart(el.dataset.add); }
    else if (el.dataset.qty) { const l = cart.find((x) => x.key === el.dataset.qty); if (l) setQty(l.key, l.qty + Number(el.dataset.d)); }
    else if (el.dataset.remove) { setQty(el.dataset.remove, 0); }
    else if (el.hasAttribute("data-open-cart")) { if (innerWidth > 880) { e.preventDefault(); $("#toast").classList.remove("show"); openDrawer(); } }
    else if (el.hasAttribute("data-close-drawer")) { closeDrawer(); }
    else if (el.hasAttribute("data-install")) { install(); }
    else if (el.hasAttribute("data-lang")) { e.preventDefault(); switchLang(el.dataset.lang); }
    else if (el.dataset.reorder) {
      const o = store.get("ts_orders", []).find((x) => x.id === el.dataset.reorder);
      if (o) { o.items.forEach((it) => byId(it.id) && addToCart(it.id, it.opt, it.qty, true)); location.hash = "#/checkout"; }
    }
  });
  $("#cartBtn").onclick = () => (innerWidth > 880 ? openDrawer() : (location.hash = "#/cart"));
  $("#drawerClose").onclick = closeDrawer;
  $("#drawerBackdrop").onclick = closeDrawer;
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeDrawer(); $("#searchbar").hidden = true; } });

  $("#searchBtn").onclick = () => { const sb = $("#searchbar"); sb.hidden = !sb.hidden; if (!sb.hidden) $("#searchInput").focus(); };
  $("#searchClose").onclick = () => { $("#searchbar").hidden = true; };
  $("#searchForm").onsubmit = (e) => { e.preventDefault(); const q = $("#searchInput").value.trim(); $("#searchbar").hidden = true; location.hash = "#/shop" + (q ? "?q=" + encodeURIComponent(q) : ""); };

  /* ---------- Static shell content (header, footer, age check) ---------- */
  function fillShell() {
    const loc = S.delivery.local;
    $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n, { age: S.minAge }); });
    $$("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml, { age: S.minAge }); });
    $$("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $$("[data-i18n-aria]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
    $$("[data-shop]").forEach((el) => { const v = P(S, el.dataset.shop); if (v != null) el.textContent = v; });
    $$("[data-shop-link=phone]").forEach((a) => { a.href = telLink(); a.textContent = S.phone; });
    $$("[data-city]").forEach((el) => { el.textContent = city(); });
    const other = L.lang === "ur" ? "en" : "ur";
    $$("[data-lang]").forEach((b) => { b.textContent = t("lang.switch"); b.setAttribute("aria-label", t("lang.switchLabel")); b.dataset.lang = other; b.lang = other; });
    $("#year").textContent = new Date().getFullYear();
    $("#announce").innerHTML = t("announce", { city: esc(city()), amt: money(loc.freeAbove), hours: esc(P(S, "hours")) });
    $("#footerAbout").textContent = t("footer.about", { tagline: P(S, "tagline"), city: city() });
    $("#footerCats").innerHTML = CATS.map((k) => `<li><a href="#/shop/${k.id}">${esc(P(k, "name"))}</a></li>`).join("");
    const soc = S.social || {};
    $("#socials").innerHTML = [["facebook", I.fb], ["instagram", I.ig], ["tiktok", I.tt]].filter(([k]) => soc[k]).map(([k, ic]) => `<a href="${esc(soc[k])}" target="_blank" rel="noopener" aria-label="${k}">${ic}</a>`).join("") + `<a href="${waLink()}" target="_blank" rel="noopener" aria-label="WhatsApp">${I.wa}</a>`;
    $("#waFloat").href = waLink(t("wa.hello"));
    const md = $("meta[name=description]"); if (md) md.content = t("hero.lead", { name: shopName(), city: city() });
  }

  /* ---------- Age gate ---------- */
  function ageGate() {
    if (store.get("ts_age_ok", false)) return;
    const g = $("#agegate"); g.hidden = false; document.body.style.overflow = "hidden";
    $("#ageYes").onclick = () => { store.set("ts_age_ok", true); g.hidden = true; document.body.style.overflow = ""; };
    $("#ageNo").onclick = () => { location.href = "https://www.google.com"; };
  }

  /* ---------- Boot ---------- */
  fillShell();
  updateCartUI();
  window.addEventListener("hashchange", () => render());
  render();
  ageGate();
  if ("serviceWorker" in navigator && location.protocol !== "file:") {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }
})();
