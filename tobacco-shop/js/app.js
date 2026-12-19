/* ==========================================================
   The Tobacco Shop — storefront app (no build step needed)
   ========================================================== */
(function () {
  "use strict";
  const S = window.SHOP, CATS = window.CATEGORIES, PRODUCTS = window.PRODUCTS;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const app = $("#app");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const money = (n) => `${S.currency} ${Number(n).toLocaleString("en-PK")}`;
  const byId = (id) => PRODUCTS.find((p) => p.id === id);
  const catName = (id) => (CATS.find((c) => c.id === id) || {}).name || "";
  const waLink = (text) => `https://wa.me/${S.whatsapp}${text ? "?text=" + encodeURIComponent(text) : ""}`;
  const telLink = () => "tel:" + S.phone.replace(/[^\d+]/g, "");

  /* ---------- Icons ---------- */
  const I = {
    truck: '<svg viewBox="0 0 24 24"><path d="M3 6h11v10H3zM14 9h4l3 3v4h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>',
    cash: '<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9v.01M18 15v.01"/></svg>',
    shield: '<svg viewBox="0 0 24 24"><path d="M12 3 4.5 6v5.5c0 4.5 3.2 8.3 7.5 9.5 4.3-1.2 7.5-5 7.5-9.5V6z"/><path d="m8.8 12 2.2 2.2 4.3-4.4"/></svg>',
    clock: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    bag: '<svg viewBox="0 0 24 24"><path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/></svg>',
    chat: '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H8l-4 4z"/><path d="M8 10h8M8 13h5"/></svg>',
    home: '<svg viewBox="0 0 24 24"><path d="M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
    pin: '<svg viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
    phone: '<svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1"/></svg>',
    star: '<svg viewBox="0 0 24 24"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/></svg>',
    gift: '<svg viewBox="0 0 24 24"><rect x="3.5" y="9" width="17" height="11" rx="1"/><path d="M2.5 9h19v-3h-19zM12 6v14M12 6c-2-3-6-3-6-.5S10 6 12 6c2 0 6 2 6-.5S14 3 12 6"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
    check: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
    box: '<svg viewBox="0 0 24 24"><path d="M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    wa: '<svg viewBox="0 0 32 32"><path fill="currentColor" d="M16 3a13 13 0 0 0-11.2 19.6L3 29l6.6-1.7A13 13 0 1 0 16 3Zm0 23.7c-2 0-4-.6-5.7-1.6l-.4-.2-3.9 1 1-3.8-.2-.4A10.7 10.7 0 1 1 16 26.7Zm5.9-8c-.3-.2-1.9-1-2.2-1-.3-.2-.5-.2-.7.1l-1 1.3c-.2.2-.4.2-.7.1a8.8 8.8 0 0 1-4.3-3.8c-.3-.6.3-.5 1-1.7.1-.2 0-.4 0-.6l-1-2.4c-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.6 0-.9.4-.3.3-1.1 1.1-1.1 2.7s1.2 3.1 1.3 3.4c.2.2 2.3 3.5 5.5 4.9 2 .9 2.8 1 3.9.8.6-.1 1.9-.8 2.1-1.5.3-.7.3-1.3.2-1.5l-.8-.3Z"/></svg>',
    fb: '<svg viewBox="0 0 24 24"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H7v4h3v8h4v-8h3l1-4h-4V8a0 0 0 0 1 0 0z"/></svg>',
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

  function addToCart(id, opt, qty = 1) {
    const p = byId(id); if (!p || p.stock === false) return;
    opt = opt || (p.options ? p.options[0].label : "");
    const key = id + "|" + opt;
    const found = cart.find((l) => l.key === key);
    if (found) found.qty += qty; else cart.push({ key, id, opt, qty });
    saveCart();
    toast(`Added <b>${esc(p.name)}</b> &nbsp;<a href="#/cart" data-open-cart>View cart</a>`);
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

  /* ---------- Toast ---------- */
  let toastT;
  function toast(html) {
    const t = $("#toast"); t.innerHTML = html; t.classList.add("show");
    clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("show"), 2600);
  }

  /* ---------- Shared bits ---------- */
  function card(p) {
    const oos = p.stock === false;
    return `
      <article class="card" style="--c:${p.color}">
        <a href="#/product/${p.id}" class="card__media" aria-label="${esc(p.name)}">
          ${p.badge ? `<span class="badge badge--${esc(p.badge)}">${esc(p.badge)}</span>` : ""}
          ${oos ? `<span class="badge badge--oos">Out of stock</span>` : ""}
          ${productArt(p)}
        </a>
        <div class="card__body">
          <span class="card__brand">${esc(p.brand)}</span>
          <a href="#/product/${p.id}" class="card__name">${esc(p.name)}</a>
          <div class="card__row">
            <span class="price">${p.options && p.options.some((o) => o.price) ? "<small class='muted' style='font-size:.7rem;font-weight:500'>from </small>" : ""}${money(p.price)}${p.old ? `<s>${money(p.old)}</s>` : ""}</span>
            <button class="add-btn" data-add="${p.id}" ${oos ? "disabled" : ""} aria-label="Add ${esc(p.name)} to cart">${I.plus}</button>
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
          ${l.opt ? `<div class="line__opt">${esc(l.opt)}</div>` : ""}
          <div class="qty qty--sm" style="margin-top:8px">
            <button data-qty="${esc(l.key)}" data-d="-1" aria-label="Decrease">−</button><span>${l.qty}</span><button data-qty="${esc(l.key)}" data-d="1" aria-label="Increase">+</button>
          </div>
        </div>
        <div class="line__right">
          <b>${money(optPrice(l.p, l.opt) * l.qty)}</b>
          <button class="line__remove" data-remove="${esc(l.key)}">Remove</button>
        </div>
      </div>`;
  }

  function totalsHTML(mode = "local") {
    const sub = subtotal(), d = mode === "nationwide" ? S.delivery.nationwide : S.delivery.local;
    const fee = deliveryFor(mode, sub), left = d.freeAbove - sub;
    return `
      ${left > 0 ? `<p class="note">Add <b>${money(left)}</b> more for <b>FREE delivery</b></p>` : `<p class="note">🎉 You've unlocked <b>FREE delivery</b></p>`}
      <div class="progress"><i style="width:${Math.min(100, (sub / d.freeAbove) * 100)}%"></i></div>
      <div class="totals">
        <div><span class="muted">Subtotal</span><span>${money(sub)}</span></div>
        <div><span class="muted">Delivery${mode === "nationwide" ? " (courier)" : " (" + esc(d.city) + ")"}</span><span>${fee ? money(fee) : "FREE"}</span></div>
        <div class="grand"><span>Total</span><span>${money(sub + fee)}</span></div>
      </div>`;
  }

  function emptyCartHTML() {
    return `<div class="empty">${I.bag}<h3>Your cart is empty</h3><p>Browse cigarettes, vapes, e-liquids and more.</p><a class="btn btn--gold" href="#/shop" data-close-drawer>Start shopping</a></div>`;
  }

  /* ---------- Cart drawer ---------- */
  function renderDrawer() {
    const ls = lines();
    $("#drawerBody").innerHTML = ls.length ? ls.map(lineHTML).join("") : emptyCartHTML();
    $("#drawerFoot").innerHTML = ls.length ? `${totalsHTML()}<a href="#/checkout" class="btn btn--gold btn--block" data-close-drawer>Checkout · Cash on Delivery</a>` : "";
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
    return `
    <section class="hero">
      <div class="container hero__grid">
        <div class="reveal">
          <span class="eyebrow"><span class="dot"></span>Now delivering across ${esc(loc.city)}</span>
          <h1>Your favourite smokes, <em>delivered</em> to your door.</h1>
          <p class="hero__lead">Cigarettes, vapes, e-liquids, cigars, rolling papers and lighters from ${esc(S.name)} — ${esc(loc.city)}'s trusted tobacco store. Order in a minute, pay cash on delivery.</p>
          <div class="hero__cta">
            <a href="#/shop" class="btn btn--gold">${I.bag} Shop now</a>
            <a href="${waLink("Assalam o Alaikum! I'd like to place an order.")}" target="_blank" rel="noopener" class="btn btn--ghost">${I.wa} Order on WhatsApp</a>
          </div>
          <div class="trust">
            <div>${I.truck}<span><b>Same-day</b>delivery</span></div>
            <div>${I.cash}<span><b>Cash on</b>delivery</span></div>
            <div>${I.shield}<span><b>100% genuine</b>products</span></div>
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
          <div><span class="kicker">Browse</span><h2>Shop by category</h2><p>Everything you'd find on our shelves at ${esc(S.address.split(",")[0])} — now a tap away.</p></div>
          <a href="#/shop" class="btn btn--ghost btn--sm">View all products →</a>
        </div>
        <div class="cats reveal">
          ${CATS.map((c) => `<a class="cat" href="#/shop/${c.id}"><div class="cat__art">${categoryArt(c.id)}</div><h3>${esc(c.name)}</h3><p>${esc(c.blurb)}</p></a>`).join("")}
        </div>
      </div>
    </section>

    <section class="section section--alt">
      <div class="container">
        <div class="section__head reveal">
          <div><span class="kicker">Most loved</span><h2>Bestsellers in ${esc(loc.city)}</h2></div>
          <a href="#/shop" class="btn btn--ghost btn--sm">See everything →</a>
        </div>
        <div class="grid reveal">${best.map(card).join("")}</div>
      </div>
    </section>

    <section class="section" id="how">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">Simple ordering</span><h2>How it works</h2><p>No account or card needed. Order online and pay the rider in cash.</p></div></div>
        <div class="steps reveal">
          <div class="step"><div class="step__icon">${I.bag}</div><h3>Pick your products</h3><p>Browse the shop and add items to your cart.</p></div>
          <div class="step"><div class="step__icon">${I.pin}</div><h3>Enter your address</h3><p>Tell us where in ${esc(loc.city)} to deliver.</p></div>
          <div class="step"><div class="step__icon">${I.chat}</div><h3>Confirm on WhatsApp</h3><p>Your order is sent to us; we confirm it within minutes.</p></div>
          <div class="step"><div class="step__icon">${I.cash}</div><h3>Pay on delivery</h3><p>Receive at your doorstep and pay cash. Valid CNIC may be checked (18+).</p></div>
        </div>
      </div>
    </section>

    <section class="section section--alt" id="delivery">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">Delivery</span><h2>Where we deliver</h2></div></div>
        <div class="delivery reveal">
          <div class="panel">
            <span class="tag">Live now</span>
            <h3>${esc(loc.city)} doorstep delivery</h3>
            <p class="muted">${esc(loc.eta)}. Riders cover the city and nearby areas, including:</p>
            <div class="chips">${loc.areas.map((a) => `<span class="chip chip--on">${esc(a)}</span>`).join("")}<span class="chip">+ more — just ask</span></div>
            <div class="facts">
              <div class="fact"><b>${money(loc.fee)}</b><span>Delivery charge</span></div>
              <div class="fact"><b>${money(loc.freeAbove)}+</b><span>Free delivery</span></div>
              <div class="fact"><b>COD</b><span>Cash on delivery</span></div>
            </div>
          </div>
          <div class="panel panel--pk">
            <span class="tag">${nat.enabled ? "Live now" : "Coming soon"}</span>
            <h3>Delivery all over Pakistan</h3>
            <p class="muted">${nat.enabled ? `Courier delivery to every major city — ${esc(nat.eta)}.` : "We're expanding! Soon we'll ship by courier to every major city in Pakistan."}</p>
            <div class="chips">${nat.cities.slice(0, 10).map((c) => `<span class="chip${nat.enabled ? " chip--on" : ""}">${esc(c)}</span>`).join("")}</div>
            ${nat.enabled ? "" : `<a class="btn btn--wa btn--sm" target="_blank" rel="noopener" href="${waLink("Hi! Please let me know when you start delivering to my city: ")}">${I.wa} Notify me on WhatsApp</a>`}
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">Why ${esc(S.name)}</span><h2>Shop with confidence</h2></div></div>
        <div class="features reveal">
          <div class="feature">${I.shield}<h3>Genuine stock only</h3><p>Original products from trusted distributors — no fakes, no smuggled goods.</p></div>
          <div class="feature">${I.clock}<h3>Fast & late</h3><p>Same-day delivery in ${esc(loc.city)}. ${esc(S.hours)}.</p></div>
          <div class="feature">${I.lock}<h3>Discreet packaging</h3><p>Orders are packed in plain, sealed bags.</p></div>
          <div class="feature">${I.chat}<h3>Real people</h3><p>Questions about a vape or flavour? Chat with us on WhatsApp.</p></div>
        </div>
      </div>
    </section>

    <section class="section section--alt" id="contact">
      <div class="container">
        <div class="section__head reveal"><div><span class="kicker">Visit us</span><h2>Come say salaam</h2><p>Prefer to see it in person? Our store is open daily.</p></div></div>
        <div class="visit reveal">
          <div class="visit__photo">
            ${S.shopPhoto ? `<img src="${esc(S.shopPhoto)}" alt="Inside ${esc(S.name)}, ${esc(loc.city)}" loading="lazy">` : ""}
            <div class="visit__caption"><b>${esc(S.name)}</b><span class="muted">${esc(S.address)}</span></div>
          </div>
          <div class="panel">
            <ul class="info-list">
              <li>${I.pin}<div><b>Address</b><span class="muted">${esc(S.address)}</span></div></li>
              <li>${I.clock}<div><b>Opening hours</b><span class="muted">${esc(S.hours)}</span></div></li>
              <li>${I.phone}<div><b>Call or WhatsApp</b><a class="gold" href="${telLink()}">${esc(S.phone)}</a></div></li>
            </ul>
            <div class="hero__cta" style="margin:0 0 20px">
              <a class="btn btn--gold btn--sm" href="${esc(S.mapsLink)}" target="_blank" rel="noopener">${I.pin} Get directions</a>
              <a class="btn btn--ghost btn--sm" href="${telLink()}">${I.phone} Call shop</a>
            </div>
            <iframe class="map" title="Map to ${esc(S.name)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="${esc(S.mapsEmbed)}"></iframe>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="faq">
      <div class="container">
        <div class="section__head reveal" style="justify-content:center;text-align:center"><div><span class="kicker">Questions</span><h2>Frequently asked</h2></div></div>
        <div class="faq reveal">
          <details><summary>How do I pay?</summary><p>Cash on delivery — you pay the rider when your order arrives. Bank transfer / Easypaisa / JazzCash can be arranged on WhatsApp.</p></details>
          <details><summary>How long does delivery take?</summary><p>Inside ${esc(loc.city)}: ${esc(loc.eta.toLowerCase())}. Orders placed close to closing time are delivered the next day.</p></details>
          <details><summary>How much is delivery?</summary><p>${money(loc.fee)} within ${esc(loc.city)}, and FREE on orders of ${money(loc.freeAbove)} or more.</p></details>
          <details><summary>Do you deliver outside ${esc(loc.city)}?</summary><p>${nat.enabled ? `Yes — we ship by courier across Pakistan (${esc(nat.eta)}).` : "Not yet. Nationwide courier delivery is coming soon — message us on WhatsApp to be notified."}</p></details>
          <details><summary>Is there an age requirement?</summary><p>Yes. We sell only to adults aged ${S.minAge}+. Our rider may ask to see your CNIC and will not hand over the order to anyone under age.</p></details>
          <details><summary>Can't find a product or flavour?</summary><p>We stock much more than is listed online. Send us a WhatsApp message and we'll check for you.</p></details>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="appcta reveal">
          <div>
            <span class="kicker">Get the app</span>
            <h2>Install ${esc(S.name)} on your phone</h2>
            <p>Add our app to your home screen for one-tap ordering — it's free, tiny and works on Android & iPhone.</p>
            <div class="hero__cta" style="margin-bottom:0">
              <button class="btn btn--gold" data-install>${I.box} Install app</button>
              <a href="#/shop" class="btn btn--ghost">Continue in browser</a>
            </div>
            <p class="small" id="iosHint" hidden style="margin-top:14px">On iPhone: tap <b>Share</b> → <b>Add to Home Screen</b>.</p>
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

  function viewShop(cat, q) {
    const sort = store.get("ts_sort", "featured");
    return `
      <section class="page-head">
        <div class="container">
          <div class="crumbs"><a href="#/">Home</a> / <a href="#/shop">Shop</a>${cat ? " / " + esc(catName(cat)) : ""}</div>
          <h1>${q ? `Results for “${esc(q)}”` : cat ? esc(catName(cat)) : "All products"}</h1>
          <p class="muted">${cat ? esc((CATS.find((c) => c.id === cat) || {}).blurb || "") : "Genuine products, delivered same day in " + esc(S.delivery.local.city) + "."}</p>
        </div>
      </section>
      <section class="container" style="padding-bottom:70px">
        <div class="toolbar">
          <div class="pills" role="tablist">
            <a class="pill ${!cat ? "active" : ""}" href="#/shop">All</a>
            ${CATS.map((c) => `<a class="pill ${cat === c.id ? "active" : ""}" href="#/shop/${c.id}">${esc(c.name)}</a>`).join("")}
          </div>
          <select class="select" id="sortSel" aria-label="Sort products">
            <option value="featured" ${sort === "featured" ? "selected" : ""}>Featured</option>
            <option value="low" ${sort === "low" ? "selected" : ""}>Price: low to high</option>
            <option value="high" ${sort === "high" ? "selected" : ""}>Price: high to low</option>
            <option value="az" ${sort === "az" ? "selected" : ""}>Name: A–Z</option>
          </select>
        </div>
        <div id="shopGrid"></div>
      </section>`;
  }
  function fillShopGrid(cat, q) {
    const sort = store.get("ts_sort", "featured");
    let list = PRODUCTS.filter((p) => !cat || p.cat === cat);
    if (q) {
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      list = list.filter((p) => { const h = `${p.name} ${p.brand} ${catName(p.cat)} ${p.desc} ${(p.options || []).map((o) => o.label).join(" ")}`.toLowerCase(); return words.every((w) => h.includes(w)); });
    }
    if (sort === "low") list.sort((a, b) => a.price - b.price);
    if (sort === "high") list.sort((a, b) => b.price - a.price);
    if (sort === "az") list.sort((a, b) => a.name.localeCompare(b.name));
    $("#shopGrid").innerHTML = list.length
      ? `<div class="grid">${list.map(card).join("")}</div>`
      : `<div class="empty">${I.search}<h3>Nothing found</h3><p>We may still have it in store — ask us on WhatsApp.</p><a class="btn btn--wa" target="_blank" rel="noopener" href="${waLink("Hi! Do you have " + (q || "") + "?")}">${I.wa} Ask on WhatsApp</a></div>`;
  }

  function viewProduct(id) {
    const p = byId(id);
    if (!p) return `<div class="container empty"><h3>Product not found</h3><a class="btn btn--gold" href="#/shop">Back to shop</a></div>`;
    const related = PRODUCTS.filter((x) => x.cat === p.cat && x.id !== p.id).slice(0, 4);
    const oos = p.stock === false;
    return `
      <section class="container">
        <div class="crumbs" style="padding-top:26px"><a href="#/">Home</a> / <a href="#/shop/${p.cat}">${esc(catName(p.cat))}</a> / ${esc(p.name)}</div>
        <div class="pd">
          <div class="pd__media" style="--c:${p.color}">${p.badge ? `<span class="badge badge--${esc(p.badge)}">${esc(p.badge)}</span>` : ""}${productArt(p)}</div>
          <div>
            <span class="card__brand">${esc(p.brand)} · ${esc(catName(p.cat))}</span>
            <h1>${esc(p.name)}</h1>
            <div class="price" id="pdPrice">${money(p.price)}${p.old ? `<s>${money(p.old)}</s>` : ""}</div>
            <p class="muted" style="margin-top:14px">${esc(p.desc)}</p>
            ${p.options ? `<div class="opt-label">${p.cat === "vapes" ? "Colour / flavour" : p.cat === "eliquids" ? "Nicotine strength" : "Choose option"}</div>
              <div class="opts" id="pdOpts">${p.options.map((o, i) => `<button class="opt ${i ? "" : "active"}" data-opt="${esc(o.label)}">${esc(o.label)}${o.price && o.price !== p.price ? ` · ${money(o.price)}` : ""}</button>`).join("")}</div>` : ""}
            <div class="opt-label">Quantity</div>
            <div class="qty"><button id="qMinus" aria-label="Decrease">−</button><span id="qVal">1</span><button id="qPlus" aria-label="Increase">+</button></div>
            <div class="pd__actions">
              <button class="btn btn--gold" id="pdAdd" ${oos ? "disabled" : ""}>${I.bag} ${oos ? "Out of stock" : "Add to cart"}</button>
              <button class="btn btn--ghost" id="pdBuy" ${oos ? "disabled" : ""}>Buy now</button>
              <a class="btn btn--wa" id="pdWa" target="_blank" rel="noopener" href="#">${I.wa} Ask</a>
            </div>
            <div class="pd__perks">
              <div>${I.truck} Same-day delivery in ${esc(S.delivery.local.city)} · ${money(S.delivery.local.fee)} (free over ${money(S.delivery.local.freeAbove)})</div>
              <div>${I.cash} Cash on delivery — pay when you receive</div>
              <div>${I.shield} 100% genuine product</div>
            </div>
          </div>
        </div>
        ${related.length ? `<div class="section__head"><h2 style="font-size:1.8rem">You may also like</h2></div><div class="grid" style="margin-bottom:70px">${related.map(card).join("")}</div>` : ""}
      </section>`;
  }
  function bindProduct(id) {
    const p = byId(id); if (!p) return;
    let opt = p.options ? p.options[0].label : "", qty = 1;
    const upd = () => {
      $("#qVal").textContent = qty;
      const pr = optPrice(p, opt);
      $("#pdPrice").innerHTML = money(pr * qty) + (p.old && pr === p.price ? `<s>${money(p.old * qty)}</s>` : "");
      $("#pdWa").href = waLink(`Hi! Is ${p.name}${opt ? " (" + opt + ")" : ""} available?`);
    };
    $$("#pdOpts .opt").forEach((b) => b.addEventListener("click", () => { $$("#pdOpts .opt").forEach((x) => x.classList.remove("active")); b.classList.add("active"); opt = b.dataset.opt; upd(); }));
    $("#qMinus").onclick = () => { qty = Math.max(1, qty - 1); upd(); };
    $("#qPlus").onclick = () => { qty = Math.min(99, qty + 1); upd(); };
    $("#pdAdd").onclick = () => addToCart(p.id, opt, qty);
    $("#pdBuy").onclick = () => { addToCart(p.id, opt, qty); location.hash = "#/checkout"; };
    upd();
  }

  function viewCart() {
    return `<section class="page-head"><div class="container"><h1>Your cart</h1></div></section><section class="container" style="max-width:720px;padding-bottom:60px" id="cartPage"></section>`;
  }
  function renderCartPage() {
    const el = $("#cartPage"); if (!el) return;
    const ls = lines();
    el.innerHTML = ls.length
      ? `${ls.map(lineHTML).join("")}<div class="panel" style="margin-top:20px">${totalsHTML()}<a href="#/checkout" class="btn btn--gold btn--block">Checkout · Cash on Delivery</a></div>`
      : emptyCartHTML();
  }

  /* ---------- Checkout ---------- */
  function viewCheckout() {
    if (!lines().length) return `<div class="container">${emptyCartHTML()}</div>`;
    const saved = store.get("ts_customer", {});
    const loc = S.delivery.local, nat = S.delivery.nationwide;
    return `
      <section class="page-head"><div class="container"><div class="crumbs"><a href="#/">Home</a> / <a href="#/cart">Cart</a> / Checkout</div><h1>Checkout</h1><p class="muted">No account needed — pay cash when your order arrives.</p></div></section>
      <section class="container checkout">
        <form class="form" id="coForm" novalidate>
          <h3>1. Delivery</h3>
          <div class="radio-cards">
            <label class="radio-card"><input type="radio" name="mode" value="local" checked><div><b>${esc(loc.city)} — doorstep delivery</b><small>${esc(loc.eta)} · ${money(loc.fee)}, free over ${money(loc.freeAbove)}</small></div></label>
            <label class="radio-card ${nat.enabled ? "" : "disabled"}"><input type="radio" name="mode" value="nationwide" ${nat.enabled ? "" : "disabled"}><div><b>Other cities in Pakistan ${nat.enabled ? "" : "· coming soon"}</b><small>${esc(nat.eta)} · ${money(nat.fee)}, free over ${money(nat.freeAbove)}</small></div></label>
          </div>

          <h3>2. Your details</h3>
          <div class="row2">
            <div class="field"><label for="fName">Full name *</label><input id="fName" name="name" autocomplete="name" value="${esc(saved.name)}" required><span class="err">Please enter your name</span></div>
            <div class="field"><label for="fPhone">Mobile number *</label><input id="fPhone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="03XX XXXXXXX" value="${esc(saved.phone)}" required><span class="err">Enter a valid Pakistani mobile number (03XX XXXXXXX)</span></div>
          </div>
          <div class="row2">
            <div class="field" id="cityField"><label for="fCity">City *</label>
              <select id="fCity" name="city"></select><span class="err">Choose a city</span></div>
            <div class="field" id="areaField"><label for="fArea">Area / sector *</label>
              <input id="fArea" name="area" list="areaList" placeholder="e.g. Supply, Mandian, Jinnahabad" value="${esc(saved.area)}" required>
              <datalist id="areaList">${loc.areas.map((a) => `<option value="${esc(a)}">`).join("")}</datalist><span class="err">Please enter your area</span></div>
          </div>
          <div class="field"><label for="fAddr">Full address *</label><textarea id="fAddr" name="address" placeholder="House / street / nearby landmark" required>${esc(saved.address)}</textarea><span class="err">Please enter your address</span></div>
          <div class="field"><label for="fNote">Order notes (optional)</label><input id="fNote" name="note" placeholder="Flavour preference, delivery time, etc."></div>

          <h3>3. Payment</h3>
          <div class="radio-cards">
            <label class="radio-card"><input type="radio" name="pay" value="Cash on Delivery" checked><div><b>Cash on Delivery</b><small>Pay the rider in cash when you receive your order</small></div></label>
            <label class="radio-card"><input type="radio" name="pay" value="Easypaisa / JazzCash / Bank transfer"><div><b>Easypaisa / JazzCash / Bank</b><small>We'll send account details on WhatsApp</small></div></label>
          </div>

          <label class="check" id="ageField"><input type="checkbox" id="fAge" required><span>I confirm I am <b>${S.minAge} years or older</b> and will show my CNIC to the rider if asked. I understand orders are not handed to minors.</span></label>
          <p class="err" id="ageErr" style="color:var(--danger);display:none;margin:-8px 0 0">Please confirm your age to continue.</p>

          <button class="btn btn--wa btn--block" type="submit" style="padding:1.1em">${I.wa} Place order via WhatsApp</button>
          <p class="small muted" style="margin:-6px 0 0;text-align:center">WhatsApp opens with your order filled in — just press send. We'll confirm within minutes.</p>
        </form>
        <aside class="panel summary">
          <h3 style="font-family:var(--serif)">Order summary</h3>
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
    const list = mode === "nationwide" ? S.delivery.nationwide.cities.filter((c) => c !== S.delivery.local.city) : [S.delivery.local.city];
    sel.innerHTML = (list.length > 1 ? `<option value="">Select city</option>` : "") + list.map((c) => `<option ${saved.city === c ? "selected" : ""}>${esc(c)}</option>`).join("");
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
    const phone = normPhone(val("phone"));
    $("#fName").closest(".field").classList.toggle("invalid", !val("name")); if (!val("name")) ok = false;
    $("#fPhone").closest(".field").classList.toggle("invalid", !phone); if (!phone) ok = false;
    $("#cityField").classList.toggle("invalid", !val("city")); if (!val("city")) ok = false;
    $("#areaField").classList.toggle("invalid", !val("area")); if (!val("area")) ok = false;
    $("#fAddr").closest(".field").classList.toggle("invalid", !val("address")); if (!val("address")) ok = false;
    const ageOk = $("#fAge").checked; $("#ageErr").style.display = ageOk ? "none" : "block"; if (!ageOk) ok = false;
    if (!ok) { const first = $(".invalid, #ageErr[style*=block]"); first && first.scrollIntoView({ behavior: "smooth", block: "center" }); return; }

    const mode = coMode(), sub = subtotal(), fee = deliveryFor(mode, sub);
    const now = new Date();
    const id = "TS-" + now.toISOString().slice(2, 10).replace(/-/g, "") + "-" + Math.random().toString(36).slice(2, 6).toUpperCase();
    const order = {
      id, date: now.toISOString(), status: "Sent on WhatsApp",
      customer: { name: val("name"), phone, city: val("city"), area: val("area"), address: val("address") },
      note: val("note"), pay: f.elements.pay.value, mode,
      items: lines().map((l) => ({ id: l.id, name: l.p.name, opt: l.opt, qty: l.qty, price: optPrice(l.p, l.opt) })),
      subtotal: sub, delivery: fee, total: sub + fee
    };
    store.set("ts_customer", order.customer);
    const orders = store.get("ts_orders", []); orders.unshift(order); store.set("ts_orders", orders.slice(0, 30));

    const msg = orderMessage(order);
    const url = waLink(msg);
    // Optional: also record the order in a Google Sheet (see README)
    if (S.orderWebhook) {
      try { fetch(S.orderWebhook, { method: "POST", mode: "no-cors", headers: { "Content-Type": "text/plain" }, body: JSON.stringify(order) }); } catch { /* ignore */ }
    }
    cart = []; saveCart();
    window.open(url, "_blank");
    location.hash = "#/success/" + id;
  }
  function orderMessage(o) {
    const L = [];
    L.push(`🛒 *New Order — ${S.name}*`, `Order #: ${o.id}`, "");
    o.items.forEach((it, i) => L.push(`${i + 1}. ${it.name}${it.opt ? " (" + it.opt + ")" : ""} × ${it.qty} = ${money(it.price * it.qty)}`));
    L.push("", `Subtotal: ${money(o.subtotal)}`, `Delivery: ${o.delivery ? money(o.delivery) : "FREE"}`, `*Total: ${money(o.total)}*`, `Payment: ${o.pay}`, "");
    L.push(`👤 ${o.customer.name}`, `📞 ${o.customer.phone}`, `📍 ${o.customer.address}, ${o.customer.area}, ${o.customer.city}`);
    if (o.note) L.push(`📝 ${o.note}`);
    L.push("", `✅ I confirm I am ${S.minAge}+ years old.`);
    return L.join("\n");
  }

  function viewSuccess(id) {
    const o = store.get("ts_orders", []).find((x) => x.id === id);
    if (!o) return viewOrders();
    return `
      <section class="container success">
        <div class="success__icon">${I.check}</div>
        <h1 style="font-size:2.3rem">Thank you, ${esc(o.customer.name.split(" ")[0])}!</h1>
        <p class="muted">Your order <b class="gold">${esc(o.id)}</b> is ready to send. Press <b>Send</b> in WhatsApp and we'll confirm it within minutes.</p>
        <div class="panel" style="text-align:left;margin:26px 0">
          ${o.items.map((it) => `<div class="totals"><div><span>${esc(it.name)}${it.opt ? ` <span class="muted">(${esc(it.opt)})</span>` : ""} × ${it.qty}</span><span>${money(it.price * it.qty)}</span></div></div>`).join("")}
          <div class="totals" style="margin-top:10px"><div><span class="muted">Delivery</span><span>${o.delivery ? money(o.delivery) : "FREE"}</span></div><div class="grand"><span>Total (${esc(o.pay)})</span><span>${money(o.total)}</span></div></div>
        </div>
        <div class="hero__cta" style="justify-content:center">
          <a class="btn btn--wa" target="_blank" rel="noopener" href="${waLink(orderMessage(o))}">${I.wa} WhatsApp didn't open? Send again</a>
          <a class="btn btn--ghost" href="#/shop">Continue shopping</a>
        </div>
        <p class="small muted">Or call us at <a class="gold" href="${telLink()}">${esc(S.phone)}</a></p>
      </section>`;
  }

  function viewOrders() {
    const orders = store.get("ts_orders", []);
    return `
      <section class="page-head"><div class="container"><h1>My orders</h1><p class="muted">Orders placed from this phone. For updates, message us on WhatsApp with your order number.</p></div></section>
      <section class="container" style="max-width:760px;padding-bottom:70px">
        ${orders.length ? orders.map((o) => `
          <div class="order-card">
            <div class="order-card__head"><div><b>${esc(o.id)}</b><div class="small muted">${new Date(o.date).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short" })}</div></div><span class="status">${esc(o.status)}</span></div>
            <p class="muted small" style="margin:0 0 12px">${o.items.map((i) => `${esc(i.name)} × ${i.qty}`).join(", ")}</p>
            <div class="card__row" style="padding:0"><span class="price">${money(o.total)}</span>
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button class="btn btn--ghost btn--sm" data-reorder="${esc(o.id)}">Order again</button>
                <a class="btn btn--wa btn--sm" target="_blank" rel="noopener" href="${waLink("Hi! What's the status of my order " + o.id + "?")}">${I.wa} Track</a>
              </div></div>
          </div>`).join("") : `<div class="empty">${I.box}<h3>No orders yet</h3><p>Your orders will appear here.</p><a class="btn btn--gold" href="#/shop">Start shopping</a></div>`}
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

  function render() {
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
    document.title = (route.name === "product" && byId(route.arg) ? byId(route.arg).name + " — " : route.name === "shop" ? "Shop — " : "") + `${S.name} ${S.delivery.local.city}`;
    if (sectionRoutes[route.name]) {
      requestAnimationFrame(() => { const t = document.getElementById(sectionRoutes[route.name]); t && t.scrollIntoView({ behavior: "smooth" }); });
    } else window.scrollTo(0, 0);
    reveal();
    updateInstallUI();
  }

  /* ---------- Scroll reveal ---------- */
  let io;
  function reveal() {
    const els = $$(".reveal");
    if (!("IntersectionObserver" in window)) { els.forEach((e) => e.classList.add("in")); return; }
    io = io || new IntersectionObserver((ents) => ents.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { threshold: 0.08, rootMargin: "0px 0px -40px 0px" });
    els.forEach((e) => io.observe(e));
  }

  /* ---------- Install (PWA) ---------- */
  let deferredPrompt = null;
  const isStandalone = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredPrompt = e; updateInstallUI(); });
  function updateInstallUI() {
    $$("[data-install]").forEach((b) => { b.hidden = isStandalone(); });
  }
  async function install() {
    if (deferredPrompt) { deferredPrompt.prompt(); await deferredPrompt.userChoice; deferredPrompt = null; return; }
    if (isIOS) { const h = $("#iosHint"); if (h) h.hidden = false; toast("Tap <b>Share</b> → <b>Add to Home Screen</b>"); return; }
    toast("Open your browser menu (⋮) and choose <b>Install app</b> / <b>Add to Home screen</b>");
  }

  /* ---------- Global events ---------- */
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-add],[data-qty],[data-remove],[data-open-cart],[data-close-drawer],[data-install],[data-reorder]");
    if (!t) return;
    if (t.dataset.add) { e.preventDefault(); addToCart(t.dataset.add); }
    else if (t.dataset.qty) { const l = cart.find((x) => x.key === t.dataset.qty); if (l) setQty(l.key, l.qty + Number(t.dataset.d)); }
    else if (t.dataset.remove) { setQty(t.dataset.remove, 0); }
    else if (t.hasAttribute("data-open-cart")) { if (innerWidth > 880) { e.preventDefault(); $("#toast").classList.remove("show"); openDrawer(); } }
    else if (t.hasAttribute("data-close-drawer")) { closeDrawer(); }
    else if (t.hasAttribute("data-install")) { install(); }
    else if (t.dataset.reorder) {
      const o = store.get("ts_orders", []).find((x) => x.id === t.dataset.reorder);
      if (o) { o.items.forEach((it) => byId(it.id) && addToCart(it.id, it.opt, it.qty)); location.hash = "#/checkout"; }
    }
  });
  $("#cartBtn").onclick = () => (innerWidth > 880 ? openDrawer() : (location.hash = "#/cart"));
  $("#drawerClose").onclick = closeDrawer;
  $("#drawerBackdrop").onclick = closeDrawer;
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeDrawer(); $("#searchbar").hidden = true; } });

  $("#searchBtn").onclick = () => { const sb = $("#searchbar"); sb.hidden = !sb.hidden; if (!sb.hidden) $("#searchInput").focus(); };
  $("#searchClose").onclick = () => { $("#searchbar").hidden = true; };
  $("#searchForm").onsubmit = (e) => { e.preventDefault(); const q = $("#searchInput").value.trim(); $("#searchbar").hidden = true; location.hash = "#/shop" + (q ? "?q=" + encodeURIComponent(q) : ""); };

  /* ---------- Static shell content ---------- */
  function fillShell() {
    $$("[data-shop]").forEach((el) => { const v = S[el.dataset.shop]; if (v != null) el.textContent = v; });
    $$("[data-shop-link=phone]").forEach((a) => { a.href = telLink(); a.textContent = S.phone; });
    $("#year").textContent = new Date().getFullYear();
    const loc = S.delivery.local;
    $("#announce").innerHTML = `🚚 <b>Free delivery</b> in ${esc(loc.city)} on orders over ${money(loc.freeAbove)} &nbsp;·&nbsp; 💵 Cash on Delivery &nbsp;·&nbsp; ${esc(S.hours)}`;
    $("#footerAbout").textContent = `${S.tagline}. Genuine cigarettes, vapes, e-liquids, cigars, papers and accessories — delivered to your doorstep in ${loc.city}.`;
    $("#footerCats").innerHTML = CATS.map((c) => `<li><a href="#/shop/${c.id}">${esc(c.name)}</a></li>`).join("");
    const soc = S.social || {};
    $("#socials").innerHTML = [["facebook", I.fb], ["instagram", I.ig], ["tiktok", I.tt]].filter(([k]) => soc[k]).map(([k, ic]) => `<a href="${esc(soc[k])}" target="_blank" rel="noopener" aria-label="${k}">${ic}</a>`).join("") + `<a href="${waLink()}" target="_blank" rel="noopener" aria-label="WhatsApp">${I.wa}</a>`;
    $("#waFloat").href = waLink("Assalam o Alaikum! I have a question.");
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
  window.addEventListener("hashchange", render);
  render();
  ageGate();
  if ("serviceWorker" in navigator && location.protocol !== "file:") {
    window.addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
  }
})();
