/* ==========================================================
   PRODUCT CATALOG — add, remove or edit products here.
   Prices are SAMPLE prices: update them to your shop prices.

   Fields:
     id        unique short code (no spaces)
     name      product name
     brand     brand name
     cat       one of the category ids below
     price     price in Rupees (for the first option)
     old       optional "was" price, shows a sale tag
     options   optional list of choices; each can change the price
     badge     optional label: "Bestseller", "New", "Sale", "Premium"
     color     main colour used for the product picture
     image     optional: path to a real photo, e.g. "images/marlboro.jpg"
     stock     false = shows "Out of stock"
     desc      short description
     desc_ur   short description in Urdu (for the Urdu website)
   ========================================================== */
window.CATEGORIES = [
  { id: "cigarettes", name: "Cigarettes",        blurb: "Local & imported packs and cartons", name_ur: "سگریٹ", blurb_ur: "مقامی اور امپورٹڈ پیکٹ اور کارٹن" },
  { id: "vapes",      name: "Vapes & Pod Kits",  blurb: "Pod systems, mods and disposables", name_ur: "ویپس اور پوڈ کٹس", blurb_ur: "پوڈ سسٹمز، موڈز اور ڈسپوزیبل" },
  { id: "eliquids",   name: "E-Liquids",         blurb: "Freebase & nic-salt refills", name_ur: "ای لیکوئڈز", blurb_ur: "فری بیس اور نک سالٹ ریفلز" },
  { id: "pods",       name: "Pods & Coils",      blurb: "Replacement pods, cartridges, coils", name_ur: "پوڈز اور کوائلز", blurb_ur: "متبادل پوڈز، کارٹریجز اور کوائلز" },
  { id: "cigars",     name: "Cigars",            blurb: "Hand-rolled & machine-made cigars", name_ur: "سگار", blurb_ur: "ہاتھ اور مشین سے بنے سگار" },
  { id: "papers",     name: "Papers & Filters",  blurb: "Rolling papers, tips, rollers", name_ur: "پیپرز اور فلٹرز", blurb_ur: "رولنگ پیپرز، ٹپس اور رولرز" },
  { id: "accessories",name: "Lighters & More",   blurb: "Lighters, cases, ashtrays, tobacco", name_ur: "لائٹرز اور مزید", blurb_ur: "لائٹرز، کیسز، ایش ٹرے اور تمباکو" }
];

window.PRODUCTS = [
  /* ---------- Cigarettes ---------- */
  { id: "c-goldleaf", name: "Gold Leaf", brand: "PTC", cat: "cigarettes", price: 620, color: "#c9a227", badge: "Bestseller",
    options: [{ label: "Pack of 20", price: 620 }, { label: "Carton (10 packs)", price: 6100 }],
    desc: "Pakistan's favourite full-flavour king size. Smooth, rich and consistent.",
    desc_ur: "پاکستان کا پسندیدہ فل فلیور کنگ سائز سگریٹ۔ ہموار، بھرپور اور یکساں ذائقہ۔" },
  { id: "c-marlboro-red", name: "Marlboro Red", brand: "Marlboro", cat: "cigarettes", price: 780, color: "#c8102e",
    options: [{ label: "Pack of 20", price: 780 }, { label: "Carton (10 packs)", price: 7700 }],
    desc: "The classic full-flavour American blend.",
    desc_ur: "کلاسک فل فلیور امریکن بلینڈ۔" },
  { id: "c-marlboro-gold", name: "Marlboro Gold", brand: "Marlboro", cat: "cigarettes", price: 780, color: "#d4af37",
    options: [{ label: "Pack of 20", price: 780 }, { label: "Carton (10 packs)", price: 7700 }],
    desc: "Lighter taste with the signature Marlboro blend.",
    desc_ur: "ہلکا ذائقہ، مارلبورو کے مخصوص بلینڈ کے ساتھ۔" },
  { id: "c-dunhill", name: "Dunhill Switch", brand: "Dunhill", cat: "cigarettes", price: 820, color: "#1f3a68", badge: "Premium",
    options: [{ label: "Pack of 20", price: 820 }, { label: "Carton (10 packs)", price: 8100 }],
    desc: "Premium blend with a menthol capsule — click to switch.",
    desc_ur: "مینتھول کیپسول کے ساتھ پریمیم بلینڈ — کیپسول دبائیں اور ذائقہ بدلیں۔" },
  { id: "c-capstan", name: "Capstan", brand: "PTC", cat: "cigarettes", price: 520, color: "#2a5ea8",
    options: [{ label: "Pack of 20", price: 520 }, { label: "Carton (10 packs)", price: 5100 }],
    desc: "Everyday king size with a balanced taste.",
    desc_ur: "متوازن ذائقے والا روزمرہ کنگ سائز سگریٹ۔" },
  { id: "c-bh", name: "Benson & Hedges", brand: "B&H", cat: "cigarettes", price: 760, color: "#b8952e",
    options: [{ label: "Pack of 20", price: 760 }, { label: "Carton (10 packs)", price: 7500 }],
    desc: "Iconic gold pack, smooth premium tobacco.",
    desc_ur: "مشہور گولڈ پیک، ہموار پریمیم تمباکو۔" },
  { id: "c-pine", name: "Pine Lights", brand: "Pine", cat: "cigarettes", price: 450, color: "#3c7a4a", stock: true,
    options: [{ label: "Pack of 20", price: 450 }, { label: "Carton (10 packs)", price: 4400 }],
    desc: "Light and easy, great value.",
    desc_ur: "ہلکا اور آسان، بہترین قیمت میں۔" },

  /* ---------- Vapes ---------- */
  { id: "v-xros4", name: "XROS 4 Pod Kit", brand: "Vaporesso", cat: "vapes", price: 7500, old: 8200, color: "#6c5ce7", badge: "Sale",
    options: [{ label: "Black" }, { label: "Silver" }, { label: "Ocean Blue" }, { label: "Rose Pink" }],
    desc: "1000mAh, adjustable airflow, MTL & RDL. Our most popular pod kit.",
    desc_ur: "1000mAh بیٹری، ایڈجسٹ ایبل ایئر فلو، MTL اور RDL۔ ہماری سب سے مقبول پوڈ کٹ۔" },
  { id: "v-caliburn-g3", name: "Caliburn G3", brand: "Uwell", cat: "vapes", price: 6800, color: "#0984e3", badge: "Bestseller",
    options: [{ label: "Black" }, { label: "Silver" }, { label: "Blue" }],
    desc: "900mAh, 25W, fast type-C charging and top-fill pods.",
    desc_ur: "900mAh بیٹری، 25W، تیز ٹائپ-C چارجنگ اور اوپر سے بھرنے والے پوڈز۔" },
  { id: "v-drags", name: "Drag S2 Kit", brand: "VOOPOO", cat: "vapes", price: 11500, color: "#2d3436", badge: "Premium",
    options: [{ label: "Carbon Black" }, { label: "Classic Brown" }],
    desc: "Powerful 60W pod mod with PnP coils for big flavour.",
    desc_ur: "PnP کوائلز کے ساتھ طاقتور 60W پوڈ موڈ — بھرپور فلیور کے لیے۔" },
  { id: "v-oxva", name: "Xlim Pro", brand: "OXVA", cat: "vapes", price: 6200, color: "#e17055", badge: "New",
    options: [{ label: "Black Carbon" }, { label: "Gunmetal" }, { label: "Green" }],
    desc: "Slim pod system with a bright screen and 1000mAh battery.",
    desc_ur: "روشن اسکرین اور 1000mAh بیٹری والا پتلا پوڈ سسٹم۔" },
  { id: "v-disposable", name: "Disposable Vape 6000 Puffs", brand: "Assorted", cat: "vapes", price: 3200, color: "#00b894",
    options: [{ label: "Blueberry Ice" }, { label: "Watermelon Ice" }, { label: "Mango" }, { label: "Mint" }, { label: "Grape" }],
    desc: "Ready to use, rechargeable, 5% nic-salt. No refilling needed.",
    desc_ur: "استعمال کے لیے تیار، ری چارج ایبل، 5% نک سالٹ۔ ریفل کی ضرورت نہیں۔" },

  /* ---------- E-Liquids ---------- */
  { id: "e-salt-30", name: "Nic Salt E-Liquid 30ml", brand: "Assorted", cat: "eliquids", price: 2200, color: "#fd79a8", badge: "Bestseller",
    options: [{ label: "20mg" }, { label: "35mg" }, { label: "50mg" }],
    desc: "Smooth nic-salt for pod kits. Flavours: Ice Mango, Strawberry Kiwi, Tobacco, Mint & more — tell us at checkout.",
    desc_ur: "پوڈ کٹس کے لیے ہموار نک سالٹ۔ فلیورز: آئس مینگو، اسٹرابیری کیوی، ٹوبیکو، منٹ اور مزید — آرڈر کرتے وقت بتائیں۔" },
  { id: "e-free-60", name: "Freebase E-Liquid 60ml", brand: "Assorted", cat: "eliquids", price: 2600, color: "#a29bfe",
    options: [{ label: "3mg" }, { label: "6mg" }],
    desc: "Big-cloud freebase juice for mods & sub-ohm tanks.",
    desc_ur: "موڈز اور سب اوہم ٹینکس کے لیے گھنے بادلوں والا فری بیس جوس۔" },
  { id: "e-tobacco", name: "Classic Tobacco Salt 30ml", brand: "Assorted", cat: "eliquids", price: 2300, color: "#8d6e63",
    options: [{ label: "20mg" }, { label: "35mg" }],
    desc: "Rich tobacco taste — the easiest switch from cigarettes.",
    desc_ur: "بھرپور تمباکو ذائقہ — سگریٹ سے ویپ پر منتقلی کا آسان ترین طریقہ۔" },
  { id: "e-ice", name: "Ice Menthol Salt 30ml", brand: "Assorted", cat: "eliquids", price: 2200, color: "#74b9ff",
    options: [{ label: "20mg" }, { label: "35mg" }, { label: "50mg" }],
    desc: "Fresh and very cool menthol hit.",
    desc_ur: "تازگی بخش اور ٹھنڈا مینتھول۔" },

  /* ---------- Pods & Coils ---------- */
  { id: "p-xros", name: "XROS Replacement Pods (4 pcs)", brand: "Vaporesso", cat: "pods", price: 1800, color: "#6c5ce7",
    options: [{ label: "0.6Ω Mesh" }, { label: "0.8Ω Mesh" }, { label: "1.0Ω" }],
    desc: "Genuine pods for all XROS devices.",
    desc_ur: "تمام XROS ڈیوائسز کے لیے اصلی پوڈز۔" },
  { id: "p-caliburn", name: "Caliburn G Pods (2 pcs)", brand: "Uwell", cat: "pods", price: 1500, color: "#0984e3",
    options: [{ label: "0.6Ω" }, { label: "0.8Ω" }, { label: "1.2Ω" }],
    desc: "Fits Caliburn G, G2, G3 and Koko Prime.",
    desc_ur: "Caliburn G، G2، G3 اور Koko Prime کے لیے موزوں۔" },
  { id: "p-pnp", name: "PnP Coils (5 pcs)", brand: "VOOPOO", cat: "pods", price: 2400, color: "#2d3436",
    options: [{ label: "VM1 0.3Ω" }, { label: "VM5 0.2Ω" }, { label: "TW30 0.15Ω" }],
    desc: "For Drag series and all PnP-compatible devices.",
    desc_ur: "Drag سیریز اور تمام PnP ڈیوائسز کے لیے۔" },

  /* ---------- Cigars ---------- */
  { id: "g-cohiba", name: "Cohiba Siglo", brand: "Cohiba", cat: "cigars", price: 9500, color: "#5d4037", badge: "Premium",
    options: [{ label: "Single" }, { label: "Tube of 3", price: 27500 }],
    desc: "Hand-rolled Cuban classic. Creamy and complex.",
    desc_ur: "ہاتھ سے بنا کلاسک کیوبن سگار۔ کریمی اور گہرا ذائقہ۔" },
  { id: "g-romeo", name: "Romeo y Julieta No.2", brand: "Romeo y Julieta", cat: "cigars", price: 6500, color: "#6d4c41",
    options: [{ label: "Single (tube)" }, { label: "Pack of 3", price: 18500 }],
    desc: "Medium-bodied, aromatic, presented in an aluminium tube.",
    desc_ur: "درمیانی شدت، خوشبودار، ایلومینیم ٹیوب میں۔" },
  { id: "g-cohiba-club", name: "Mini Cigarillos (10 pcs)", brand: "Assorted", cat: "cigars", price: 2400, color: "#795548",
    options: [{ label: "Original" }, { label: "Vanilla" }, { label: "Cherry" }],
    desc: "Short smoke, rich flavour, pocket-sized tin.",
    desc_ur: "مختصر مگر بھرپور ذائقہ، جیب میں آنے والے ڈبے میں۔" },

  /* ---------- Papers & Filters ---------- */
  { id: "r-raw", name: "RAW Classic King Size Slim", brand: "RAW", cat: "papers", price: 450, color: "#b08d57", badge: "Bestseller",
    options: [{ label: "Single booklet" }, { label: "Box of 50", price: 19500 }],
    desc: "Natural unrefined papers, 32 leaves.",
    desc_ur: "قدرتی اَن ریفائنڈ پیپرز، 32 پتے۔" },
  { id: "r-ocb", name: "OCB Premium Slim", brand: "OCB", cat: "papers", price: 400, color: "#222222",
    options: [{ label: "Single booklet" }, { label: "Box of 50", price: 17500 }],
    desc: "Ultra-thin, slow burning papers.",
    desc_ur: "انتہائی باریک، آہستہ جلنے والے پیپرز۔" },
  { id: "r-tips", name: "Filter Tips / Roaches", brand: "RAW", cat: "papers", price: 300, color: "#c8a165",
    options: [{ label: "Perforated" }, { label: "Wide" }],
    desc: "Unbleached tips, 50 per booklet.",
    desc_ur: "بغیر بلیچ کی فلٹر ٹپس، ہر بُک لیٹ میں 50۔" },
  { id: "r-roller", name: "Rolling Machine 110mm", brand: "RAW", cat: "papers", price: 1200, color: "#9c7b4e",
    desc: "Roll perfect king-size every time.",
    desc_ur: "ہر بار پرفیکٹ کنگ سائز رول بنائیں۔" },

  /* ---------- Accessories ---------- */
  { id: "a-zippo", name: "Zippo Windproof Lighter", brand: "Zippo", cat: "accessories", price: 6500, color: "#9e9e9e", badge: "Premium",
    options: [{ label: "Brushed Chrome" }, { label: "Black Matte", price: 7200 }, { label: "Gold Dust", price: 8000 }],
    desc: "Genuine Zippo with lifetime guarantee. Gift ready.",
    desc_ur: "تاحیات گارنٹی کے ساتھ اصلی Zippo۔ تحفے کے لیے بہترین۔" },
  { id: "a-clipper", name: "Clipper Lighter", brand: "Clipper", cat: "accessories", price: 250, color: "#e84393",
    options: [{ label: "Single" }, { label: "Pack of 4", price: 900 }],
    desc: "Refillable, reliable and colourful.",
    desc_ur: "دوبارہ بھرنے کے قابل، قابلِ اعتماد اور رنگا رنگ۔" },
  { id: "a-torch", name: "Jet Torch Lighter", brand: "Assorted", cat: "accessories", price: 1500, color: "#ff7675",
    desc: "Windproof jet flame — perfect for cigars.",
    desc_ur: "ہوا میں نہ بجھنے والا جیٹ شعلہ — سگار کے لیے بہترین۔" },
  { id: "a-case", name: "Metal Cigarette Case", brand: "Assorted", cat: "accessories", price: 1800, color: "#636e72",
    desc: "Holds 20 king size. Slim and stylish.",
    desc_ur: "20 کنگ سائز سگریٹ کی گنجائش۔ پتلا اور اسٹائلش۔" },
  { id: "a-ashtray", name: "Glass Ashtray", brand: "Assorted", cat: "accessories", price: 900, color: "#81ecec",
    desc: "Heavy crystal-cut glass ashtray.",
    desc_ur: "بھاری کرسٹل کٹ شیشے کی ایش ٹرے۔" },
  { id: "a-cutter", name: "Cigar Cutter", brand: "Assorted", cat: "accessories", price: 1300, color: "#b2bec3",
    desc: "Double-blade stainless steel guillotine cutter.",
    desc_ur: "دو دھاری اسٹین لیس اسٹیل سگار کٹر۔" }
];
