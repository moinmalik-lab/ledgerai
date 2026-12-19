/* ==========================================================
   LANGUAGES — English & Urdu text for the whole website.
   To change any wording, edit the text in quotes below.
   {name}, {city}, {amt} etc. are filled in automatically.
   ========================================================== */
window.STRINGS = {
  en: {
    // Header, menu, footer
    "nav.home": "Home", "nav.shop": "Shop", "nav.delivery": "Delivery", "nav.orders": "My Orders", "nav.contact": "Contact",
    "tab.cart": "Cart", "tab.orders": "Orders",
    "lang.switch": "اردو", "lang.switchLabel": "اردو میں دیکھیں",
    "search.placeholder": "Search Marlboro, XROS, RAW, Zippo…", "search.close": "Close", "search.label": "Search products",
    "cart.open": "Open cart", "cart.title": "Your Cart", "cart.close": "Close cart",
    "footer.shop": "Shop", "footer.help": "Help", "footer.visit": "Visit us",
    "footer.deliveryLink": "Delivery areas & charges", "footer.track": "Track my orders", "footer.faq": "FAQs", "footer.contact": "Contact us",
    "footer.about": "{tagline}. Genuine cigarettes, vapes, e-liquids, cigars, papers and accessories — delivered to your doorstep in {city}.",
    "footer.warning": "<strong>Warning:</strong> Smoking and vaping are injurious to health. Nicotine is an addictive chemical. Products are sold only to adults aged {age} or over — valid CNIC may be checked on delivery.",
    "footer.rights": "All rights reserved.",
    "announce": "🚚 <b>Free delivery</b> in {city} on orders over {amt} &nbsp;·&nbsp; 💳 Easypaisa · JazzCash · Bank transfer &nbsp;·&nbsp; {hours}",

    // Age check
    "age.title": "Are you {age} or older?",
    "age.body": "This website sells tobacco and nicotine products. You must be an adult to enter. By continuing you confirm you are of legal age.",
    "age.yes": "Yes, I'm {age}+", "age.no": "No, take me back", "age.note": "Smoking and vaping are injurious to health.",

    // Common
    "money": "{currency} {n}", "from": "from {price}", "free": "FREE",
    "badge.Bestseller": "Bestseller", "badge.New": "New", "badge.Sale": "Sale", "badge.Premium": "Premium", "oos": "Out of stock",
    "add.aria": "Add {name} to cart", "toast.added": "Added <b>{name}</b>", "toast.view": "View cart",
    "qty.dec": "Decrease", "qty.inc": "Increase", "remove": "Remove",
    "totals.more": "Add <b>{amt}</b> more for <b>FREE delivery</b>", "totals.unlocked": "🎉 You've unlocked <b>FREE delivery</b>",
    "totals.subtotal": "Subtotal", "totals.delivery": "Delivery", "totals.courier": "courier", "totals.total": "Total",
    "cart.empty": "Your cart is empty", "cart.emptyText": "Browse cigarettes, vapes, e-liquids and more.", "cart.start": "Start shopping",
    "cart.checkout": "Proceed to checkout", "cart.page": "Your cart",
    "arrow": "→", "crumb.home": "Home", "crumb.shop": "Shop", "crumb.cart": "Cart",

    // Home
    "hero.eyebrow": "Now delivering across {city}",
    "hero.title": "Your favourite smokes, <em>delivered</em> to your door.",
    "hero.lead": "Cigarettes, vapes, e-liquids, cigars, rolling papers and lighters from {name} — {city}'s trusted tobacco store. Order in a minute, pay easily by Easypaisa, JazzCash or bank transfer.",
    "hero.shop": "Shop now", "hero.wa": "Order on WhatsApp", "wa.hello": "Assalam o Alaikum! I'd like to place an order.",
    "trust.1a": "Same-day", "trust.1b": "delivery", "trust.2a": "Easypaisa &", "trust.2b": "JazzCash", "trust.3a": "100% genuine", "trust.3b": "products",
    "cats.kicker": "Browse", "cats.title": "Shop by category", "cats.text": "Everything you'd find on our shelves at {place} — now a tap away.", "cats.all": "View all products",
    "best.kicker": "Most loved", "best.title": "Bestsellers in {city}", "best.all": "See everything",
    "how.kicker": "Simple ordering", "how.title": "How it works", "how.text": "No account needed. Order online, pay in advance by Easypaisa, JazzCash or bank transfer, and we deliver to your door.",
    "how.1t": "Pick your products", "how.1p": "Browse the shop and add items to your cart.",
    "how.2t": "Place your order", "how.2p": "Enter your address in {city} — your order is sent to us on WhatsApp.",
    "how.3t": "Pay in advance", "how.3p": "Send the amount by Easypaisa, JazzCash or bank and share the payment screenshot.",
    "how.4t": "Doorstep delivery", "how.4p": "We dispatch as soon as your payment is confirmed. Valid CNIC may be checked ({age}+).",
    "del.kicker": "Delivery", "del.title": "Where we deliver", "del.live": "Live now", "del.soon": "Coming soon",
    "del.localTitle": "{city} doorstep delivery", "del.localText": "{eta}. Riders cover the city and nearby areas, including:", "del.more": "+ more — just ask",
    "del.fee": "Delivery charge", "del.free": "Free delivery", "del.prepaid": "Prepaid", "del.prepaidText": "Easypaisa · JazzCash · Bank", "del.pkTitle": "Delivery all over Pakistan", "del.pkOn": "Courier delivery to every major city — {eta}.",
    "del.pkOff": "We're expanding! Soon we'll ship by courier to every major city in Pakistan.",
    "del.notify": "Notify me on WhatsApp", "del.notifyMsg": "Hi! Please let me know when you start delivering to my city: ",
    "why.kicker": "Why {name}", "why.title": "Shop with confidence",
    "why.1t": "Genuine stock only", "why.1p": "Original products from trusted distributors — no fakes, no smuggled goods.",
    "why.2t": "Fast & late", "why.2p": "Same-day delivery in {city}. {hours}.",
    "why.3t": "Discreet packaging", "why.3p": "Orders are packed in plain, sealed bags.",
    "why.4t": "Real people", "why.4p": "Questions about a vape or flavour? Chat with us on WhatsApp.",
    "visit.kicker": "Visit us", "visit.title": "Come say salaam", "visit.text": "Prefer to see it in person? Our store is open daily.",
    "visit.address": "Address", "visit.hours": "Opening hours", "visit.call": "Call or WhatsApp", "visit.directions": "Get directions", "visit.callBtn": "Call shop",
    "visit.photoAlt": "Inside {name}, {city}", "visit.mapTitle": "Map to {name}",
    "faq.kicker": "Questions", "faq.title": "Frequently asked",
    "faq.q1": "How do I pay?", "faq.a1": "In advance only — by Easypaisa, JazzCash or bank transfer. After you place your order, send the payment and share the screenshot on WhatsApp. We dispatch as soon as it's confirmed.", "faq.q7": "Do you offer cash on delivery?", "faq.a7": "No. All orders are paid in advance — this keeps our prices low and lets us dispatch your order right away.",
    "faq.q2": "How long does delivery take?", "faq.a2": "Inside {city}: {eta} after your payment is confirmed. Orders confirmed close to closing time are delivered the next day.",
    "faq.q3": "How much is delivery?", "faq.a3": "{fee} within {city}, and FREE on orders of {free} or more.",
    "faq.q4": "Do you deliver outside {city}?", "faq.a4on": "Yes — we ship by courier across Pakistan ({eta}).",
    "faq.a4off": "Not yet. Nationwide courier delivery is coming soon — message us on WhatsApp to be notified.",
    "faq.q5": "Is there an age requirement?", "faq.a5": "Yes. We sell only to adults aged {age}+. Our rider may ask to see your CNIC and will not hand over the order to anyone under age.",
    "faq.q6": "Can't find a product or flavour?", "faq.a6": "We stock much more than is listed online. Send us a WhatsApp message and we'll check for you.",
    "app.kicker": "Get the app", "app.title": "Install {name} on your phone",
    "app.text": "Add our app to your home screen for one-tap ordering — it's free, tiny and works on Android & iPhone.",
    "app.install": "Install app", "app.browser": "Continue in browser",
    "app.ios": "On iPhone: tap <b>Share</b> → <b>Add to Home Screen</b>.",
    "app.iosToast": "Tap <b>Share</b> → <b>Add to Home Screen</b>",
    "app.androidToast": "Open your browser menu (⋮) and choose <b>Install app</b> / <b>Add to Home screen</b>",

    // Shop
    "shop.results": "Results for “{q}”", "shop.all": "All products", "shop.allText": "Genuine products, delivered same day in {city}.", "shop.pillAll": "All",
    "sort.label": "Sort products", "sort.featured": "Featured", "sort.low": "Price: low to high", "sort.high": "Price: high to low", "sort.az": "Name: A–Z",
    "shop.none": "Nothing found", "shop.noneText": "We may still have it in store — ask us on WhatsApp.", "shop.ask": "Ask on WhatsApp", "shop.askMsg": "Hi! Do you have {q}?",
    "title.shop": "Shop",

    // Product
    "pd.notFound": "Product not found", "pd.back": "Back to shop",
    "pd.optVapes": "Colour / flavour", "pd.optLiquids": "Nicotine strength", "pd.opt": "Choose option", "pd.qty": "Quantity",
    "pd.add": "Add to cart", "pd.buy": "Buy now", "pd.ask": "Ask", "pd.askMsg": "Hi! Is {item} available?",
    "pd.perk1": "Same-day delivery in {city} · {fee} (free over {free})", "pd.perk2": "Pay in advance by Easypaisa, JazzCash or bank transfer", "pd.perk3": "100% genuine product",
    "pd.related": "You may also like",

    // Checkout
    "co.title": "Checkout", "co.text": "No account needed. Pay in advance by Easypaisa, JazzCash or bank transfer — we deliver once payment is received.",
    "co.s1": "1. Delivery", "co.local": "{city} — doorstep delivery", "co.localSub": "{eta} · {fee}, free over {free}",
    "co.other": "Other cities in Pakistan", "co.soon": " · coming soon",
    "co.s2": "2. Your details", "co.name": "Full name *", "co.nameErr": "Please enter your name",
    "co.phone": "Mobile number *", "co.phoneErr": "Enter a valid Pakistani mobile number (03XX XXXXXXX)",
    "co.city": "City *", "co.cityErr": "Choose a city", "co.citySelect": "Select city",
    "co.area": "Area / sector *", "co.areaPh": "e.g. Supply, Mandian, Jinnahabad", "co.areaErr": "Please enter your area",
    "co.addr": "Full address *", "co.addrPh": "House / street / nearby landmark", "co.addrErr": "Please enter your address",
    "co.note": "Order notes (optional)", "co.notePh": "Flavour preference, delivery time, etc.",
    "co.s3": "3. Payment", "pay.cod": "Cash on Delivery", "pay.easypaisa": "Easypaisa", "pay.jazzcash": "JazzCash", "pay.bank": "Bank transfer", "pay.number": "Account number", "pay.title": "Account title", "pay.bankName": "Bank", "pay.iban": "IBAN", "pay.later": "Account details will be sent to you on WhatsApp.", "pay.note": "<b>Advance payment only.</b> Your order is dispatched after the payment is received. Cash on delivery is not available.", "copy": "Copy", "copied": "Copied", "co.age": "I confirm I am <b>{age} years or older</b> and will show my CNIC to the rider if asked. I understand orders are not handed to minors.",
    "co.ageErr": "Please confirm your age to continue.",
    "co.submit": "Place order via WhatsApp", "co.submitNote": "WhatsApp opens with your order filled in — press send. Then make the payment and send us the screenshot; we dispatch as soon as it's confirmed.",
    "co.summary": "Order summary",

    // WhatsApp order message
    "msg.title": "🛒 *New Order — {name}*", "msg.no": "Order #", "msg.payment": "Payment", "msg.advance": "advance payment", "msg.screenshot": "📸 I will send the payment screenshot.", "msg.age": "✅ I confirm I am {age}+ years old.",

    // Success & orders
    "ok.thanks": "Thank you, {first}!",
    "ok.text": "Your order <b class=\"gold\">{id}</b> is ready. Press <b>Send</b> in WhatsApp, then complete the payment below.", "ok.payTitle": "Complete your payment", "ok.amount": "Amount to pay", "ok.ref": "Write your order number <b>{id}</b> in the payment reference / notes.", "ok.after": "After paying, send us the screenshot on WhatsApp. We'll dispatch your order as soon as the payment is confirmed.", "ok.shot": "Send payment screenshot", "ok.shotMsg": "Assalam o Alaikum! Payment for order {id} ({amt}) — screenshot attached.",
    "ok.totalPay": "Total ({pay})", "ok.resend": "WhatsApp didn't open? Send again", "ok.continue": "Continue shopping", "ok.call": "Or call us at",
    "orders.title": "My orders", "orders.text": "Orders placed from this phone. For updates, message us on WhatsApp with your order number.",
    "orders.again": "Order again", "orders.track": "Track", "orders.trackMsg": "Hi! What's the status of my order {id}?",
    "orders.none": "No orders yet", "orders.noneText": "Your orders will appear here.", "status.awaiting": "Awaiting payment", "status.sent": "Sent on WhatsApp"
  },

  ur: {
    "nav.home": "ہوم", "nav.shop": "دکان", "nav.delivery": "ڈیلیوری", "nav.orders": "میرے آرڈرز", "nav.contact": "رابطہ",
    "tab.cart": "کارٹ", "tab.orders": "آرڈرز",
    "lang.switch": "EN", "lang.switchLabel": "View in English",
    "search.placeholder": "تلاش کریں: Marlboro, XROS, RAW, Zippo…", "search.close": "بند کریں", "search.label": "مصنوعات تلاش کریں",
    "cart.open": "کارٹ کھولیں", "cart.title": "آپ کا کارٹ", "cart.close": "کارٹ بند کریں",
    "footer.shop": "خریداری", "footer.help": "مدد", "footer.visit": "ہمارا پتہ",
    "footer.deliveryLink": "ڈیلیوری کے علاقے اور چارجز", "footer.track": "اپنا آرڈر ٹریک کریں", "footer.faq": "عام سوالات", "footer.contact": "ہم سے رابطہ کریں",
    "footer.about": "{tagline}۔ اصلی سگریٹ، ویپس، ای لیکوئڈز، سگار، پیپرز اور لوازمات — {city} میں آپ کی دہلیز تک۔",
    "footer.warning": "<strong>انتباہ:</strong> تمباکو نوشی اور ویپنگ صحت کے لیے مضر ہے۔ نکوٹین ایک نشہ آور کیمیکل ہے۔ مصنوعات صرف {age} سال یا اس سے زائد عمر کے بالغ افراد کو فروخت کی جاتی ہیں — ڈیلیوری پر شناختی کارڈ چیک کیا جا سکتا ہے۔",
    "footer.rights": "جملہ حقوق محفوظ ہیں۔",
    "announce": "🚚 {city} میں {amt} سے زائد کے آرڈر پر <b>مفت ڈیلیوری</b> &nbsp;·&nbsp; 💳 ایزی پیسہ · جاز کیش · بینک ٹرانسفر &nbsp;·&nbsp; {hours}",

    "age.title": "کیا آپ کی عمر {age} سال یا اس سے زیادہ ہے؟",
    "age.body": "یہ ویب سائٹ تمباکو اور نکوٹین مصنوعات فروخت کرتی ہے۔ داخل ہونے کے لیے آپ کا بالغ ہونا ضروری ہے۔ آگے بڑھ کر آپ تصدیق کرتے ہیں کہ آپ قانونی عمر کے ہیں۔",
    "age.yes": "جی ہاں، میری عمر {age}+ ہے", "age.no": "نہیں، واپس جائیں", "age.note": "تمباکو نوشی اور ویپنگ صحت کے لیے مضر ہے۔",

    "money": "{n} روپے", "from": "{price} سے شروع", "free": "مفت",
    "badge.Bestseller": "بیسٹ سیلر", "badge.New": "نیا", "badge.Sale": "سیل", "badge.Premium": "پریمیم", "oos": "دستیاب نہیں",
    "add.aria": "{name} کارٹ میں شامل کریں", "toast.added": "<b>{name}</b> کارٹ میں شامل ہو گیا", "toast.view": "کارٹ دیکھیں",
    "qty.dec": "کم کریں", "qty.inc": "زیادہ کریں", "remove": "ہٹائیں",
    "totals.more": "<b>مفت ڈیلیوری</b> کے لیے مزید <b>{amt}</b> کی خریداری کریں", "totals.unlocked": "🎉 آپ کو <b>مفت ڈیلیوری</b> مل گئی ہے",
    "totals.subtotal": "ذیلی کل", "totals.delivery": "ڈیلیوری", "totals.courier": "کوریئر", "totals.total": "کل رقم",
    "cart.empty": "آپ کا کارٹ خالی ہے", "cart.emptyText": "سگریٹ، ویپس، ای لیکوئڈز اور بہت کچھ دیکھیں۔", "cart.start": "خریداری شروع کریں",
    "cart.checkout": "آرڈر مکمل کرنے کے لیے آگے بڑھیں", "cart.page": "آپ کا کارٹ",
    "arrow": "←", "crumb.home": "ہوم", "crumb.shop": "دکان", "crumb.cart": "کارٹ",

    "hero.eyebrow": "اب پورے {city} میں ڈیلیوری",
    "hero.title": "آپ کا پسندیدہ تمباکو، اب <em>گھر بیٹھے</em> حاصل کریں۔",
    "hero.lead": "{name} سے سگریٹ، ویپس، ای لیکوئڈز، سگار، رولنگ پیپرز اور لائٹرز — {city} کا قابلِ اعتماد تمباکو اسٹور۔ ایک منٹ میں آرڈر کریں، ادائیگی ایزی پیسہ، جاز کیش یا بینک ٹرانسفر سے کریں۔",
    "hero.shop": "ابھی خریدیں", "hero.wa": "واٹس ایپ پر آرڈر کریں", "wa.hello": "السلام علیکم! مجھے آرڈر دینا ہے۔",
    "trust.1a": "اسی دن", "trust.1b": "ڈیلیوری", "trust.2a": "ایزی پیسہ اور", "trust.2b": "جاز کیش", "trust.3a": "100% اصلی", "trust.3b": "مصنوعات",
    "cats.kicker": "دیکھیں", "cats.title": "کیٹیگری کے مطابق خریداری", "cats.text": "{place} میں ہماری دکان کی ہر چیز — اب صرف ایک ٹچ کی دوری پر۔", "cats.all": "تمام مصنوعات دیکھیں",
    "best.kicker": "سب سے زیادہ پسندیدہ", "best.title": "{city} کی بیسٹ سیلرز", "best.all": "سب دیکھیں",
    "how.kicker": "آسان آرڈر", "how.title": "آرڈر کیسے کریں", "how.text": "اکاؤنٹ کی ضرورت نہیں۔ آن لائن آرڈر کریں، ایزی پیسہ، جاز کیش یا بینک ٹرانسفر سے پیشگی ادائیگی کریں، اور ہم آپ کے دروازے تک پہنچا دیں گے۔",
    "how.1t": "مصنوعات منتخب کریں", "how.1p": "دکان دیکھیں اور اشیاء کارٹ میں شامل کریں۔",
    "how.2t": "آرڈر دیں", "how.2p": "{city} میں اپنا پتہ درج کریں — آپ کا آرڈر واٹس ایپ پر ہمیں موصول ہو جائے گا۔",
    "how.3t": "پیشگی ادائیگی", "how.3p": "رقم ایزی پیسہ، جاز کیش یا بینک سے بھیجیں اور ادائیگی کا اسکرین شاٹ شیئر کریں۔",
    "how.4t": "گھر تک ڈیلیوری", "how.4p": "ادائیگی کی تصدیق ہوتے ہی آرڈر روانہ کر دیا جاتا ہے۔ شناختی کارڈ چیک کیا جا سکتا ہے ({age}+)۔",
    "del.kicker": "ڈیلیوری", "del.title": "ہم کہاں ڈیلیور کرتے ہیں", "del.live": "ابھی دستیاب", "del.soon": "جلد آ رہا ہے",
    "del.localTitle": "{city} میں گھر تک ڈیلیوری", "del.localText": "{eta}۔ ہمارے رائیڈرز شہر اور قریبی علاقوں میں ڈیلیوری کرتے ہیں، بشمول:", "del.more": "+ مزید — پوچھ لیں",
    "del.fee": "ڈیلیوری چارجز", "del.free": "مفت ڈیلیوری", "del.prepaid": "پیشگی ادائیگی", "del.prepaidText": "ایزی پیسہ · جاز کیش · بینک", "del.pkTitle": "پورے پاکستان میں ڈیلیوری", "del.pkOn": "ہر بڑے شہر میں کوریئر کے ذریعے ڈیلیوری — {eta}۔",
    "del.pkOff": "ہم اپنا دائرہ بڑھا رہے ہیں! جلد ہی پاکستان کے ہر بڑے شہر میں کوریئر کے ذریعے ڈیلیوری ہوگی۔",
    "del.notify": "واٹس ایپ پر اطلاع لیں", "del.notifyMsg": "السلام علیکم! جب آپ میرے شہر میں ڈیلیوری شروع کریں تو مجھے بتائیں: ",
    "why.kicker": "{name} ہی کیوں", "why.title": "اعتماد کے ساتھ خریداری کریں",
    "why.1t": "صرف اصلی مال", "why.1p": "قابلِ اعتماد ڈسٹری بیوٹرز سے اصلی مصنوعات — نہ نقلی، نہ اسمگل شدہ۔",
    "why.2t": "تیز ڈیلیوری، رات دیر تک", "why.2p": "{city} میں اسی دن ڈیلیوری۔ {hours}۔",
    "why.3t": "محفوظ پیکنگ", "why.3p": "آرڈرز سادہ اور سیل بند تھیلوں میں پیک کیے جاتے ہیں۔",
    "why.4t": "فوری جواب", "why.4p": "کسی ویپ یا فلیور کے بارے میں سوال ہے؟ واٹس ایپ پر ہم سے بات کریں۔",
    "visit.kicker": "ہماری دکان", "visit.title": "تشریف لائیں", "visit.text": "خود دیکھنا چاہتے ہیں؟ ہماری دکان روزانہ کھلی ہے۔",
    "visit.address": "پتہ", "visit.hours": "اوقاتِ کار", "visit.call": "کال یا واٹس ایپ", "visit.directions": "راستہ دیکھیں", "visit.callBtn": "دکان پر کال کریں",
    "visit.photoAlt": "{name}، {city} کا اندرونی منظر", "visit.mapTitle": "{name} کا نقشہ",
    "faq.kicker": "سوالات", "faq.title": "عام سوالات",
    "faq.q1": "ادائیگی کیسے کروں؟", "faq.a1": "صرف پیشگی ادائیگی — ایزی پیسہ، جاز کیش یا بینک ٹرانسفر کے ذریعے۔ آرڈر دینے کے بعد رقم بھیجیں اور واٹس ایپ پر اسکرین شاٹ شیئر کریں۔ تصدیق ہوتے ہی آرڈر روانہ کر دیا جاتا ہے۔", "faq.q7": "کیا کیش آن ڈیلیوری کی سہولت ہے؟", "faq.a7": "جی نہیں۔ تمام آرڈرز کی ادائیگی پیشگی ہوتی ہے — اس طرح ہم قیمتیں کم رکھتے ہیں اور آپ کا آرڈر فوراً روانہ کر دیتے ہیں۔",
    "faq.q2": "ڈیلیوری میں کتنا وقت لگتا ہے؟", "faq.a2": "{city} کے اندر: ادائیگی کی تصدیق کے بعد {eta}۔ دکان بند ہونے کے قریب تصدیق شدہ آرڈرز اگلے دن ڈیلیور کیے جاتے ہیں۔",
    "faq.q3": "ڈیلیوری چارجز کتنے ہیں؟", "faq.a3": "{city} کے اندر {fee}، اور {free} یا اس سے زائد کے آرڈر پر ڈیلیوری مفت۔",
    "faq.q4": "کیا آپ {city} سے باہر ڈیلیور کرتے ہیں؟", "faq.a4on": "جی ہاں — ہم پورے پاکستان میں کوریئر کے ذریعے بھیجتے ہیں ({eta})۔",
    "faq.a4off": "ابھی نہیں۔ ملک بھر میں کوریئر ڈیلیوری جلد شروع ہو رہی ہے — اطلاع کے لیے واٹس ایپ پر پیغام بھیجیں۔",
    "faq.q5": "کیا عمر کی کوئی شرط ہے؟", "faq.a5": "جی ہاں۔ ہم صرف {age} سال یا اس سے زائد عمر کے افراد کو فروخت کرتے ہیں۔ رائیڈر آپ کا شناختی کارڈ دیکھ سکتا ہے اور کم عمر افراد کو آرڈر حوالے نہیں کیا جائے گا۔",
    "faq.q6": "مطلوبہ پروڈکٹ یا فلیور نہیں مل رہا؟", "faq.a6": "ہمارے پاس آن لائن دکھائی گئی اشیاء سے کہیں زیادہ اسٹاک موجود ہے۔ واٹس ایپ پر پیغام بھیجیں، ہم آپ کے لیے چیک کر لیں گے۔",
    "app.kicker": "ایپ حاصل کریں", "app.title": "{name} کی ایپ اپنے فون پر انسٹال کریں",
    "app.text": "ایک ٹچ میں آرڈر کے لیے ہماری ایپ اپنی ہوم اسکرین پر شامل کریں — یہ مفت اور ہلکی پھلکی ہے، اور اینڈرائیڈ اور آئی فون دونوں پر چلتی ہے۔",
    "app.install": "ایپ انسٹال کریں", "app.browser": "براؤزر میں جاری رکھیں",
    "app.ios": "آئی فون پر: <b>Share</b> دبائیں، پھر <b>Add to Home Screen</b> منتخب کریں۔",
    "app.iosToast": "<b>Share</b> دبائیں، پھر <b>Add to Home Screen</b>",
    "app.androidToast": "براؤزر مینو (⋮) کھولیں اور <b>Install app</b> یا <b>Add to Home screen</b> منتخب کریں",

    "shop.results": "“{q}” کے نتائج", "shop.all": "تمام مصنوعات", "shop.allText": "اصلی مصنوعات، {city} میں اسی دن ڈیلیوری۔", "shop.pillAll": "سب",
    "sort.label": "ترتیب", "sort.featured": "نمایاں", "sort.low": "قیمت: کم سے زیادہ", "sort.high": "قیمت: زیادہ سے کم", "sort.az": "نام: A–Z",
    "shop.none": "کچھ نہیں ملا", "shop.noneText": "ہو سکتا ہے یہ دکان میں موجود ہو — واٹس ایپ پر پوچھ لیں۔", "shop.ask": "واٹس ایپ پر پوچھیں", "shop.askMsg": "السلام علیکم! کیا آپ کے پاس {q} دستیاب ہے؟",
    "title.shop": "دکان",

    "pd.notFound": "پروڈکٹ نہیں ملی", "pd.back": "دکان پر واپس جائیں",
    "pd.optVapes": "رنگ / فلیور", "pd.optLiquids": "نکوٹین کی مقدار", "pd.opt": "انتخاب کریں", "pd.qty": "تعداد",
    "pd.add": "کارٹ میں شامل کریں", "pd.buy": "ابھی خریدیں", "pd.ask": "پوچھیں", "pd.askMsg": "السلام علیکم! کیا {item} دستیاب ہے؟",
    "pd.perk1": "{city} میں اسی دن ڈیلیوری · {fee} ({free} سے زائد پر مفت)", "pd.perk2": "ایزی پیسہ، جاز کیش یا بینک ٹرانسفر سے پیشگی ادائیگی", "pd.perk3": "100% اصلی پروڈکٹ",
    "pd.related": "یہ بھی پسند آ سکتے ہیں",

    "co.title": "آرڈر کی تکمیل", "co.text": "اکاؤنٹ کی ضرورت نہیں۔ ایزی پیسہ، جاز کیش یا بینک ٹرانسفر سے پیشگی ادائیگی کریں — رقم موصول ہوتے ہی ڈیلیوری کی جائے گی۔",
    "co.s1": "1. ڈیلیوری", "co.local": "{city} — گھر تک ڈیلیوری", "co.localSub": "{eta} · {fee}، {free} سے زائد پر مفت",
    "co.other": "پاکستان کے دیگر شہر", "co.soon": " · جلد آ رہا ہے",
    "co.s2": "2. آپ کی معلومات", "co.name": "پورا نام *", "co.nameErr": "براہ کرم اپنا نام درج کریں",
    "co.phone": "موبائل نمبر *", "co.phoneErr": "درست پاکستانی موبائل نمبر درج کریں (03XX XXXXXXX)",
    "co.city": "شہر *", "co.cityErr": "شہر منتخب کریں", "co.citySelect": "شہر منتخب کریں",
    "co.area": "علاقہ / سیکٹر *", "co.areaPh": "مثلاً سپلائی، مانڈیاں، جناح آباد", "co.areaErr": "براہ کرم اپنا علاقہ درج کریں",
    "co.addr": "مکمل پتہ *", "co.addrPh": "مکان نمبر / گلی / قریبی نشانی", "co.addrErr": "براہ کرم اپنا پتہ درج کریں",
    "co.note": "آرڈر سے متعلق ہدایات (اختیاری)", "co.notePh": "پسندیدہ فلیور، ڈیلیوری کا وقت وغیرہ",
    "co.s3": "3. ادائیگی", "pay.cod": "کیش آن ڈیلیوری", "pay.easypaisa": "ایزی پیسہ", "pay.jazzcash": "جاز کیش", "pay.bank": "بینک ٹرانسفر", "pay.number": "اکاؤنٹ نمبر", "pay.title": "اکاؤنٹ ٹائٹل", "pay.bankName": "بینک", "pay.iban": "IBAN", "pay.later": "اکاؤنٹ کی تفصیلات آپ کو واٹس ایپ پر بھیج دی جائیں گی۔", "pay.note": "<b>صرف پیشگی ادائیگی۔</b> رقم موصول ہونے کے بعد آپ کا آرڈر روانہ کیا جاتا ہے۔ کیش آن ڈیلیوری کی سہولت دستیاب نہیں۔", "copy": "کاپی", "copied": "کاپی ہو گیا", "co.age": "میں تصدیق کرتا/کرتی ہوں کہ میری عمر <b>{age} سال یا اس سے زیادہ</b> ہے اور ضرورت پڑنے پر رائیڈر کو اپنا شناختی کارڈ دکھاؤں گا/گی۔ مجھے معلوم ہے کہ کم عمر افراد کو آرڈر نہیں دیا جاتا۔",
    "co.ageErr": "آگے بڑھنے کے لیے براہ کرم اپنی عمر کی تصدیق کریں۔",
    "co.submit": "واٹس ایپ کے ذریعے آرڈر دیں", "co.submitNote": "واٹس ایپ آپ کے آرڈر کی تفصیل کے ساتھ کھلے گا — Send دبائیں۔ پھر ادائیگی کریں اور ہمیں اسکرین شاٹ بھیجیں؛ تصدیق ہوتے ہی آرڈر روانہ کر دیا جائے گا۔",
    "co.summary": "آرڈر کا خلاصہ",

    "msg.title": "🛒 *نیا آرڈر — {name}*", "msg.no": "آرڈر نمبر", "msg.payment": "ادائیگی", "msg.advance": "پیشگی ادائیگی", "msg.screenshot": "📸 میں ادائیگی کا اسکرین شاٹ بھیج رہا/رہی ہوں۔", "msg.age": "✅ میں تصدیق کرتا/کرتی ہوں کہ میری عمر {age}+ سال ہے۔",

    "ok.thanks": "شکریہ، {first}!",
    "ok.text": "آپ کا آرڈر <b class=\"gold\">{id}</b> تیار ہے۔ واٹس ایپ میں <b>Send</b> دبائیں، پھر نیچے دی گئی ہدایات کے مطابق ادائیگی کریں۔", "ok.payTitle": "ادائیگی مکمل کریں", "ok.amount": "قابلِ ادائیگی رقم", "ok.ref": "ادائیگی کے ریفرنس / نوٹ میں اپنا آرڈر نمبر <b>{id}</b> لکھیں۔", "ok.after": "ادائیگی کے بعد واٹس ایپ پر ہمیں اسکرین شاٹ بھیجیں۔ تصدیق ہوتے ہی آپ کا آرڈر روانہ کر دیا جائے گا۔", "ok.shot": "ادائیگی کا اسکرین شاٹ بھیجیں", "ok.shotMsg": "السلام علیکم! آرڈر {id} کی ادائیگی ({amt}) — اسکرین شاٹ منسلک ہے۔",
    "ok.totalPay": "کل رقم ({pay})", "ok.resend": "واٹس ایپ نہیں کھلا؟ دوبارہ بھیجیں", "ok.continue": "خریداری جاری رکھیں", "ok.call": "یا ہمیں کال کریں:",
    "orders.title": "میرے آرڈرز", "orders.text": "اس فون سے دیے گئے آرڈرز۔ اپڈیٹ کے لیے اپنے آرڈر نمبر کے ساتھ واٹس ایپ پر پیغام بھیجیں۔",
    "orders.again": "دوبارہ آرڈر کریں", "orders.track": "ٹریک کریں", "orders.trackMsg": "السلام علیکم! میرے آرڈر {id} کی کیا صورتحال ہے؟",
    "orders.none": "ابھی کوئی آرڈر نہیں", "orders.noneText": "آپ کے آرڈرز یہاں نظر آئیں گے۔", "status.awaiting": "ادائیگی کا انتظار", "status.sent": "واٹس ایپ پر بھیجا گیا"
  }
};

/* Product options shown in Urdu (the English name is still used in the order). */
window.OPTION_UR = {
  "Pack of 20": "20 کا پیکٹ", "Carton (10 packs)": "کارٹن (10 پیکٹ)", "Single": "ایک عدد", "Pack of 4": "4 کا پیک",
  "Single (tube)": "ایک عدد (ٹیوب)", "Pack of 3": "3 کا پیک", "Tube of 3": "3 کی ٹیوب",
  "Single booklet": "ایک بُک لیٹ", "Box of 50": "50 کا ڈبہ", "Perforated": "سوراخ دار", "Wide": "چوڑی",
  "Black": "کالا", "Silver": "سلور", "Blue": "نیلا", "Ocean Blue": "سمندری نیلا", "Rose Pink": "گلابی",
  "Carbon Black": "کاربن بلیک", "Classic Brown": "کلاسک براؤن", "Black Carbon": "بلیک کاربن", "Gunmetal": "گن میٹل", "Green": "سبز",
  "Brushed Chrome": "برشڈ کروم", "Black Matte": "میٹ بلیک", "Gold Dust": "گولڈ ڈسٹ",
  "Original": "اوریجنل", "Vanilla": "ونیلا", "Cherry": "چیری", "Mango": "آم", "Mint": "پودینہ", "Grape": "انگور",
  "Blueberry Ice": "بلیو بیری آئس", "Watermelon Ice": "تربوز آئس"
};

(function () {
  const params = new URLSearchParams(location.search);
  let lang = params.get("lang");
  if (lang !== "en" && lang !== "ur") { try { lang = localStorage.getItem("ts_lang"); } catch { lang = null; } }
  if (lang !== "ur") lang = "en";

  const I18N = window.I18N = {
    get lang() { return lang; },
    t(key, vars) {
      let s = (STRINGS[lang] && STRINGS[lang][key]) ?? STRINGS.en[key] ?? key;
      if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] != null ? vars[k] : m));
      return s;
    },
    // Returns the Urdu version of a field (e.g. desc_ur) when Urdu is on and it exists
    pick(obj, field) {
      if (!obj) return "";
      return (lang === "ur" && obj[field + "_ur"]) || obj[field];
    },
    // Same, for parallel lists such as areas / areas_ur
    pickList(obj, field) {
      return (lang === "ur" && Array.isArray(obj[field + "_ur"]) && obj[field + "_ur"].length) ? obj[field + "_ur"] : obj[field];
    },
    opt(label) { return lang === "ur" ? (OPTION_UR[label] || label) : label; },
    apply() {
      document.documentElement.lang = lang;
      document.documentElement.dir = lang === "ur" ? "rtl" : "ltr";
    },
    set(l) {
      lang = l === "ur" ? "ur" : "en";
      try { localStorage.setItem("ts_lang", lang); } catch { /* private mode */ }
      I18N.apply();
    }
  };
  I18N.apply();
})();
