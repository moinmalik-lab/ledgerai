# The Tobacco Shop — Website & Mobile App

Online store for **The Tobacco Shop, Yousaf Jamal Plaza, Abbottabad**.
Customers browse products, add them to a cart and place an order that arrives on the shop's **WhatsApp (0336 3671775)** with every detail filled in.
Payment is **in advance only** (Easypaisa, JazzCash or bank transfer). The order is dispatched once payment is received. There is no cash on delivery.

The same site is also an **installable mobile app** (a "Progressive Web App") on Android and iPhone.
It has its own icon, opens full screen, has a bottom tab bar, and keeps working on a weak connection.

| English | اردو |
|---|---|
| ![English](screenshots/landing-en-desktop.jpg) | ![Urdu](screenshots/landing-ur-desktop.jpg) |

---

## What's included

| Feature | Details |
|---|---|
| Landing page | Hero, categories, bestsellers, how it works, delivery areas, why us, shop photo + map, FAQ, install-app banner |
| Shop | 7 categories, search, sort, product pages with options (pack/carton, colour, nicotine strength) |
| Cart | Slide-out cart on desktop, full page on mobile, free-delivery progress bar |
| Checkout | Name, mobile (validated for Pakistani numbers), area, address, notes, payment method (Easypaisa / JazzCash / Bank transfer, advance only), 18+ confirmation |
| Payment | After ordering, the customer sees the amount, your account details with copy buttons, and a **Send payment screenshot** button for WhatsApp. Orders show as *Awaiting payment* |
| Orders | Sent to your WhatsApp with an order number; customer sees "My Orders" with "Order again" and "Track" |
| Delivery | Abbottabad live now (Rs 150, free over Rs 3,000). Nationwide shipping is built in and can be switched on in one line |
| English & Urdu | Full Urdu version (right-to-left layout, Nastaliq font). Customers switch with the **اردو / EN** button in the header or on the age check, and the site remembers their choice. WhatsApp orders arrive in the customer's language. Link straight to Urdu with `?lang=ur` |
| Compliance | 18+ age gate on first visit, age checkbox at checkout, health warning in the footer |
| Mobile app | Installable, offline support, app icon, home-screen shortcuts (Shop / Cart / Orders) |

No database, no monthly server cost: it is plain HTML, CSS and JavaScript.

---

## Editing your shop (no coding needed)

Open the files in any text editor (Notepad works).

### 1. Shop details: `js/config.js`
Phone, WhatsApp number, address, hours, delivery fee, free-delivery amount, delivery areas, and social media links.

**To start delivering all over Pakistan**, change:
```js
nationwide: {
  enabled: false,   // ← change to true
```
Checkout then offers "Other cities in Pakistan", using the courier fee you set.

### 2. Payment accounts: `js/config.js` → `payment`
Fill in your Easypaisa, JazzCash and bank details so customers can pay straight after ordering:
```js
payment: {
  easypaisa: { number: "0336 3671775", title: "Your Name" },
  jazzcash:  { number: "03XX XXXXXXX", title: "Your Name" },
  bank:      { name: "Meezan Bank", title: "The Tobacco Shop", account: "0123456789", iban: "PK00MEZN0000000123456789" }
},
```
Leave a field empty (`""`) and the site says "Account details will be sent to you on WhatsApp" instead.

### 3. Products and prices: `js/products.js`
⚠️ **The prices in this file are SAMPLE prices. Update them to your real prices before going live.**

Each product looks like this:
```js
{ id: "c-goldleaf", name: "Gold Leaf", brand: "PTC", cat: "cigarettes", price: 620, color: "#c9a227", badge: "Bestseller",
  options: [{ label: "Pack of 20", price: 620 }, { label: "Carton (10 packs)", price: 6100 }],
  desc: "Pakistan's favourite full-flavour king size." },
```
- **Out of stock:** add `stock: false`
- **Sale price:** add `old: 8200` (shows the old price crossed out)
- **Real photo:** put the photo in `images/` and add `image: "images/goldleaf.jpg"`. Square photos on a plain background look best.
- **New product:** copy an existing line, then change the `id` (it must be unique) and the details.

### 4. Urdu text: `js/i18n.js`
All website wording, in English (`en:`) and Urdu (`ur:`), is in this one file. Change the text between the quotes.
- Urdu shop details (address, hours, delivery areas and city names) are the fields ending in `_ur` in `js/config.js`.
- Urdu product descriptions are `desc_ur` in `js/products.js`, and Urdu category names are `name_ur`.
- Product names and brands (Gold Leaf, XROS, Zippo…) stay in English in both versions, as customers know them.
- When you add a product, add a `desc_ur` too. If you leave it out, the Urdu site shows the English description.

### 5. Shop photo
`images/shop-interior.jpg` is cropped from your Google Maps listing. Replace it with a sharper photo of your own, using the same file name.

> After changing files on a live site, open `sw.js` and change `ts-v1` to `ts-v2` (then `ts-v3`, and so on). Installed apps then pick up the update.

---

## Putting it online (free)

Any of these work. **Netlify Drop** is the easiest:

1. **Netlify Drop:** go to https://app.netlify.com/drop and drag the whole `tobacco-shop` folder onto the page. You get a link like `thetobaccoshop.netlify.app`. Create a free account to keep it and change the name.
2. **Cloudflare Pages** or **GitHub Pages:** also free, and they update automatically from this GitHub repository.
3. **Your own domain** (for example `thetobaccoshop.pk`): buy it from PKNIC or any registrar, then connect it in Netlify or Cloudflare (Domain settings → Add custom domain).

The site must be served over **https** for the app install to work. All three options above do this automatically.

### Test on your computer
```bash
cd tobacco-shop
python3 -m http.server 8080
# open http://localhost:8080
```

---

## The mobile app

Once the site is online, customers install it like this:
- **Android (Chrome):** tap **Install app** on the home page, or open the ⋮ menu → *Install app*.
- **iPhone (Safari):** tap **Share** → **Add to Home Screen**.

It gets the shop icon, opens full screen without a browser bar, and has a bottom tab bar (Home, Shop, Cart, Orders, Contact).

### Why not Google Play / App Store?
Both stores **do not allow apps that sell tobacco or vape products**:
- Google Play's *Tobacco and alcohol* policy does not allow apps that facilitate the sale of tobacco, including e-cigarettes and vapes.
- Apple's App Review Guideline 1.4.3 has the same restriction.

A store app would most likely be rejected or removed. The installable web app avoids that and does the same job.

---

## Optional: save every order to a Google Sheet

Every order already arrives on WhatsApp. If you also want a spreadsheet of all orders:

1. Create a Google Sheet → **Extensions → Apps Script** and paste in this script:
   ```js
   function doPost(e) {
     const o = JSON.parse(e.postData.contents);
     const sh = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
     if (sh.getLastRow() === 0) sh.appendRow(["Date","Order #","Name","Phone","City","Area","Address","Items","Total","Payment","Note"]);
     sh.appendRow([new Date(o.date), o.id, o.customer.name, o.customer.phone, o.customer.city, o.customer.area,
       o.customer.address, o.items.map(i => `${i.name}${i.opt ? " (" + i.opt + ")" : ""} x${i.qty}`).join(", "),
       o.total, o.pay, o.note]);
     return ContentService.createTextOutput("ok");
   }
   ```
2. **Deploy → New deployment → Web app**. Set "Who has access" to **Anyone**, then copy the URL.
3. Paste the URL into `orderWebhook: ""` in `js/config.js`.

---

## Legal reminders (please read)
- Sell only to customers **18 or older**. Riders should check the CNIC on delivery when in doubt.
- Pakistan restricts **tobacco advertising and promotion**. Online sale and delivery of tobacco and vape products may need specific permission from your district or provincial authorities. Please confirm with a local lawyer or the district administration before advertising the site.
- Sell only tax-paid stock with the required health warnings. Do not sell smuggled or non-duty-paid cigarettes.
- Facebook, Instagram and Google Ads generally **do not allow paid ads for tobacco or vapes**. Share the site link organically: WhatsApp status, your Google Maps listing (add the website there), a printed QR code at the counter, and on bags and receipts.

---

## Files

```
tobacco-shop/
├── index.html            Page layout (header, footer, cart, age check)
├── css/styles.css        Design (colours, fonts, layout)
├── js/i18n.js            ← ALL WEBSITE TEXT (English + Urdu)
├── js/config.js          ← YOUR SHOP DETAILS
├── js/products.js        ← YOUR PRODUCTS & PRICES
├── js/art.js             Product illustrations (used until you add photos)
├── js/app.js             Shop logic (cart, checkout, WhatsApp orders)
├── manifest.webmanifest  Mobile-app settings (name, icon, colours)
├── sw.js                 Offline support for the app
├── icons/                App icons
└── images/               Photos
```
