/* ==========================================================
   SHOP SETTINGS — edit this file to update your details.
   No coding knowledge needed: change the text between quotes.
   ========================================================== */
window.SHOP = {
  name: "The Tobacco Shop",
  tagline: "Abbottabad's Smoke & Vape Store",
  // Urdu versions (fields ending in _ur are shown on the Urdu website)
  name_ur: "دی ٹوبیکو شاپ",
  tagline_ur: "ایبٹ آباد کا سموک اور ویپ اسٹور",

  // WhatsApp number that receives orders. International format, digits only.
  // Example: 03001234567  ->  "923001234567"
  whatsapp: "923363671775",
  phone: "0336 3671775",            // shown on the site
  email: "",                         // optional

  address: "Yousaf Jamal Plaza, Abbottabad, Khyber Pakhtunkhwa",
  hours: "Open daily · closes 11:00 PM",
  address_ur: "یوسف جمال پلازہ، ایبٹ آباد، خیبر پختونخوا",
  hours_ur: "روزانہ کھلا · رات 11 بجے تک",
  // Paste your Google Maps link here (Share → Copy link)
  mapsLink: "https://www.google.com/maps/search/?api=1&query=The+Tobacco+Shop+Yousaf+Jamal+Plaza+Abbottabad",
  // Map shown on the Contact section
  mapsEmbed: "https://maps.google.com/maps?q=The%20Tobacco%20Shop%2C%20Yousaf%20Jamal%20Plaza%2C%20Abbottabad&z=16&output=embed",
  // Photo of your shop (replace with your own high-quality photo any time)
  shopPhoto: "images/shop-interior.jpg",

  social: {
    facebook: "",
    instagram: "",
    tiktok: ""
  },

  currency: "Rs",

  /* ---------- PAYMENT (advance payment only — no cash on delivery) ----------
     Add your account details so customers can pay straight away.
     Leave a field empty ("") and the website will instead say
     "Account details will be sent to you on WhatsApp". */
  payment: {
    easypaisa: { number: "", title: "" },          // e.g. number: "0336 3671775", title: "Your Name"
    jazzcash:  { number: "", title: "" },
    bank:      { name: "", title: "", account: "", iban: "" }   // e.g. name: "Meezan Bank"
  },

  delivery: {
    // Local delivery inside Abbottabad
    local: {
      city: "Abbottabad",
      city_ur: "ایبٹ آباد",
      fee: 150,
      freeAbove: 3000,               // free delivery when the order is this much or more
      eta: "Same day · usually 45–90 minutes",
      eta_ur: "اسی دن · عموماً 45 سے 90 منٹ میں",
      areas: [
        "Supply", "Mandian", "Jinnahabad", "Cantt", "Kakul", "Nawanshehr",
        "Fawara Chowk", "Habibullah Colony", "PMA Road", "Link Road",
        "Banda Dilazak", "Mirpur", "Kehal", "Shimla Hill", "Main Bazaar"
      ],
      // Same areas in Urdu, in the same order
      areas_ur: [
        "سپلائی", "مانڈیاں", "جناح آباد", "کینٹ", "کاکول", "نواں شہر",
        "فوارہ چوک", "حبیب اللہ کالونی", "پی ایم اے روڈ", "لنک روڈ",
        "بانڈہ دلازک", "میرپور", "کیہال", "شملہ پہاڑی", "مین بازار"
      ]
    },
    // Set enabled: true when you start delivering all over Pakistan
    nationwide: {
      enabled: false,
      fee: 350,
      freeAbove: 8000,
      eta: "2–5 working days by courier",
      eta_ur: "کوریئر کے ذریعے 2 سے 5 کاروباری دن",
      cities: [
        "Islamabad", "Rawalpindi", "Lahore", "Karachi", "Peshawar", "Mansehra",
        "Haripur", "Multan", "Faisalabad", "Quetta", "Sialkot", "Gujranwala",
        "Hyderabad", "Mardan", "Murree", "Muzaffarabad"
      ],
      cities_ur: [
        "اسلام آباد", "راولپنڈی", "لاہور", "کراچی", "پشاور", "مانسہرہ",
        "ہری پور", "ملتان", "فیصل آباد", "کوئٹہ", "سیالکوٹ", "گوجرانوالہ",
        "حیدرآباد", "مردان", "مری", "مظفرآباد"
      ]
    }
  },

  minAge: 18,

  // OPTIONAL: paste a Google Apps Script web-app URL here to also save every
  // order into a Google Sheet (see README.md, "Saving orders to Google Sheets").
  orderWebhook: ""
};
