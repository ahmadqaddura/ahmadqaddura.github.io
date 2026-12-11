/*
 * Language switch for ahmadqaddura.com
 *
 * English is the default. Every page also exists in Arabic under /ar/
 * (built by scripts/build_catalog.py), for example /ar/gallery.html.
 * The button in the menu moves between the two versions of the same page.
 * A link with ?lang=ar or ?lang=en is sent to that version.
 *
 * How the Arabic text gets onto the page:
 *  1. Interface text (menus, buttons, labels) is translated by matching the
 *     English text against the dictionary below, including text that the
 *     page's scripts add later.
 *  2. Elements with data-ar="..." show that Arabic text instead of their
 *     English text (used for cartoon titles and descriptions).
 *  3. Blocks marked class="only-en" / class="only-ar" are shown only in
 *     that language (used for long paragraphs such as the biography).
 *
 * Load this file in <head> without defer, so the page direction is set
 * before anything is drawn.
 */
(function () {
    "use strict";

    var AR_PREFIX = "/ar/";

    function pathIsArabic(path) {
        return path === "/ar" || path.indexOf(AR_PREFIX) === 0;
    }

    // Address of the same page in the other language
    function counterpartUrl(toLang) {
        var url = new URL(location.href);
        url.searchParams.delete("lang");
        var path = url.pathname;
        if (toLang === "ar" && !pathIsArabic(path)) {
            url.pathname = AR_PREFIX + path.replace(/^\//, "");
        } else if (toLang === "en" && pathIsArabic(path)) {
            url.pathname = "/" + path.replace(/^\/ar\/?/, "");
        }
        return url.toString();
    }

    var lang = pathIsArabic(location.pathname) ? "ar" : "en";

    // ?lang=ar on an English address (or the reverse): go to the right page
    try {
        var asked = new URLSearchParams(location.search).get("lang");
        if ((asked === "ar" || asked === "en") && asked !== lang) {
            location.replace(counterpartUrl(asked));
        }
    } catch (_) {}
    var isAr = lang === "ar";
    var root = document.documentElement;

    if (isAr) {
        root.setAttribute("lang", "ar");
        root.setAttribute("dir", "rtl");
        root.classList.add("lang-ar");
    } else {
        root.classList.add("lang-en");
    }

    var MONTHS_AR = {
        January: "يناير", February: "فبراير", March: "مارس", April: "أبريل",
        May: "مايو", June: "يونيو", July: "يوليو", August: "أغسطس",
        September: "سبتمبر", October: "أكتوبر", November: "نوفمبر", December: "ديسمبر"
    };
    var MONTH_NUM = {
        "01": "January", "02": "February", "03": "March", "04": "April",
        "05": "May", "06": "June", "07": "July", "08": "August",
        "09": "September", "10": "October", "11": "November", "12": "December"
    };

    // English interface text -> Arabic. Keys are the English text with
    // spaces collapsed.
    var DICT = {
        // Header, menu, footer
        "Ahmad Qaddura": "أحمد قدورة",
        "Editorial Cartoonist & Satirical Illustrator": "رسام كاريكاتير صحفي",
        "Home": "الرئيسية",
        "Gallery": "المعرض",
        "Press & Projects": "الصحافة والمشاريع",
        "Store": "المتجر",
        "About & Contact": "عني والتواصل",
        "© 2026 Ahmad Qaddura. All rights reserved.": "© 2026 أحمد قدورة. جميع الحقوق محفوظة.",

        // Home
        "Latest Cartoons": "أحدث الرسومات",
        "Most recent editorial works": "أحدث الأعمال الصحفية",
        "Loading latest cartoons...": "جارٍ تحميل أحدث الرسومات...",
        "View Complete Gallery →": "تصفّح المعرض كاملاً ←",
        "From the Shop": "من المتجر",
        "Cartoons on apparel, mugs & prints • Printed & shipped worldwide": "رسومات على الملابس والأكواب والمطبوعات • طباعة وشحن إلى كل أنحاء العالم",
        "Visit Full Store →": "زيارة المتجر كاملاً ←",
        "View & Buy →": "عرض وشراء ←",
        "Also on Redbubble": "متوفر أيضاً على Redbubble",
        "Stickers, posters, mugs, apparel & official Fan Art • Shipped worldwide by Redbubble": "ملصقات، بوسترات، أكواب، ملابس وأعمال Fan Art مرخّصة • شحن عالمي عبر Redbubble",
        "Official Fan Art": "فان آرت مرخّص",
        "\"Trustfall\" T-Shirt": "تيشيرت \"Trustfall\"",
        "\"Trustfall\" Ceramic Mug": "كوب \"Trustfall\"",
        "\"Back to it then\" Sweatshirt": "سويتشيرت \"Back to it then\"",
        "\"Back to it then\" Coffee Mug": "كوب \"Back to it then\"",
        "View on Redbubble →": "عرض على Redbubble ←",
        "Shop All on Redbubble →": "تسوّق الكل على Redbubble ←",
        "International Platforms & Licensing": "منصات دولية وترخيص",
        "Follow my work or license cartoons internationally": "تابع أعمالي أو رخّص رسوماتي دولياً",
        "Syndication": "توزيع صحفي",
        "International editorial cartoon platform & press syndication.": "منصة دولية للكاريكاتير الصحفي والتوزيع على الصحف.",
        "View Profile →": "عرض الملف ←",
        "Press Licensing": "ترخيص صحفي",
        "Global library for press & commercial cartoon licensing.": "مكتبة عالمية لترخيص الرسومات للصحافة والاستخدام التجاري.",
        "No cartoons published yet.": "لم تُنشر رسومات بعد.",
        "Unable to load latest cartoons right now.": "تعذّر تحميل أحدث الرسومات حالياً.",
        "Read more": "اقرأ المزيد",
        "Like": "إعجاب",
        "Unlike": "إلغاء الإعجاب",
        "Share": "مشاركة",
        "Like cartoon": "أعجبني الرسم",
        "Share cartoon": "مشاركة الرسم",

        // Gallery
        "Complete Gallery": "المعرض الكامل",
        "Loading...": "جارٍ التحميل...",
        "Year:": "السنة:",
        "All": "الكل",
        "Loading gallery...": "جارٍ تحميل المعرض...",
        "All Works": "كل الأعمال",
        "Search cartoons...": "ابحث في الرسومات...",
        "Search cartoons or tags": "ابحث في الرسومات أو الوسوم",
        "Filter cartoons by year": "تصفية الرسومات حسب السنة",
        "No cartoons found matching your search.": "لا توجد رسومات تطابق بحثك.",
        "Unable to load gallery right now.": "تعذّر تحميل المعرض حالياً.",
        "1 work": "عمل واحد",
        "← Previous": "السابق →",
        "Next →": "التالي ←",
        "Clear": "مسح",
        "Clear search": "مسح البحث",
        "Clear filter": "إلغاء التصفية",

        // Press & Projects
        "Section:": "القسم:",
        "Press": "صحافة",
        "Books": "كتب",
        "Projects": "مشاريع",
        "Loading archive...": "جارٍ تحميل الأرشيف...",
        "Search archive...": "ابحث في الأرشيف...",
        "Search press, books, or projects": "ابحث في الصحافة أو الكتب أو المشاريع",
        "Filter by section": "تصفية حسب القسم",
        "No matching entries found.": "لا توجد نتائج مطابقة.",
        "External link": "رابط خارجي",
        "Story": "قصة",
        "0 entries": "لا توجد نتائج",
        "1 entry": "نتيجة واحدة",
        "Unable to load Press & Projects right now. Please refresh the page.": "تعذّر تحميل الصحافة والمشاريع حالياً. يُرجى تحديث الصفحة.",
        "Press & Projects Archive": "أرشيف الصحافة والمشاريع",
        "View Publication": "عرض المنشور",
        "View Publication →": "عرض المنشور ←",
        "Back to Press & Projects": "العودة إلى الصحافة والمشاريع",
        "← Back to Press & Projects": "→ العودة إلى الصحافة والمشاريع",
        "More from Press & Projects": "المزيد من الصحافة والمشاريع",

        // Store
        "Make a donation": "قدّم تبرّعاً",
        "Donate on Ko-fi →": "تبرّع عبر Ko-fi ←",
        "Your support helps me make more editorial cartoons! Thank you!": "دعمك يساعدني على رسم المزيد من الكاريكاتير الصحفي! شكراً لك!",
        "Custom": "مبلغ آخر",
        "Official Online Store": "المتجر الرسمي",
        "Please read before ordering": "يُرجى القراءة قبل الطلب",
        "Printing, Shipping & Customer Service by Fourthwall": "الطباعة والشحن وخدمة الزبائن عن طريق Fourthwall",
        "All products in the official online store are printed, packed and shipped worldwide by Fourthwall. Fourthwall also handles all customer service for these orders: delivery, tracking, damaged or wrong items, sizes, returns and refunds.": "جميع منتجات المتجر الرسمي تتم طباعتها وتغليفها وشحنها إلى كل أنحاء العالم عن طريق موقع Fourthwall، وهو المسؤول أيضاً عن خدمة الزبائن بالكامل لهذه الطلبات: التوصيل والتتبّع والمنتجات التالفة أو الخاطئة والمقاسات والإرجاع واسترداد المال.",
        "For any question or problem with an order, please contact Fourthwall support directly through the store's contact page and include your order number. Orders placed on Redbubble are handled by Redbubble.": "لأي سؤال أو مشكلة في طلبك، يُرجى التواصل مباشرة مع خدمة دعم Fourthwall عبر صفحة التواصل في المتجر مع ذكر رقم الطلب. أما الطلبات من Redbubble فتتولاها Redbubble.",
        "Contact Store Support →": "التواصل مع دعم المتجر ←",
        "Show less": "عرض أقل",
        "Browse by collection • Choose a product type to explore all designs": "تصفّح حسب المجموعة • اختر نوع المنتج لاستعراض كل التصاميم",
        "Visit Online Store →": "زيارة المتجر ←",
        "← All Collections": "→ كل المجموعات",
        "All Collections": "كل المجموعات",
        "Collection:": "المجموعة:",
        "Choose a collection": "اختر مجموعة",
        "Loading collections from the official store...": "جارٍ تحميل المجموعات من المتجر الرسمي...",
        "Open Collection on Store ↗": "فتح المجموعة في المتجر ↗",
        "Shop My Work": "تسوّق أعمالي",
        "Orders, printing & worldwide shipping are handled directly by each platform": "تتولى كل منصة الطلبات والطباعة والشحن الدولي مباشرة",
        "Qaddura Press • Printed Products": "مطبوعات قدورة • منتجات مطبوعة",
        "My cartoons printed on everyday products—t-shirts, hoodies, mugs, posters, tote bags, and stickers—printed and shipped worldwide by Redbubble.": "رسوماتي مطبوعة على منتجات يومية: قمصان وهوديات وأكواب وملصقات جدارية وحقائب قماشية وملصقات صغيرة، تطبعها Redbubble وتشحنها إلى كل أنحاء العالم.",
        "T-Shirts": "قمصان",
        "Mugs": "أكواب",
        "Posters": "ملصقات",
        "Shop on Redbubble →": "تسوّق على Redbubble ←",
        "Official Store • shop.ahmadqaddura.com": "المتجر الرسمي • shop.ahmadqaddura.com",
        "High-resolution digital licenses, original artwork files, and printed apparel—fulfilled, shipped worldwide, and supported directly by Fourthwall.": "تراخيص رقمية عالية الدقة وملفات الأعمال الأصلية وملابس مطبوعة، تتولى Fourthwall تجهيزها وشحنها إلى كل أنحاء العالم ودعمها مباشرة.",
        "Digital Files": "ملفات رقمية",
        "Apparel": "ملابس",
        "Licenses": "تراخيص",
        "Shop on Fourthwall →": "تسوّق على Fourthwall ←",
        "Editorial & Digital Licensing": "الترخيص الصحفي والرقمي",
        "Rights for newspapers, books & organizations": "حقوق النشر للصحف والكتب والمؤسسات",
        "Standard Press & Web": "صحافة وويب: الترخيص القياسي",
        "Single Publication License": "ترخيص لنشر واحد",
        "High-resolution print-ready artwork (300 DPI) with non-exclusive usage rights for a single newspaper issue, magazine article, blog post, or academic presentation.": "ملف عالي الدقة جاهز للطباعة (300 DPI) مع حق استخدام غير حصري لعدد واحد من صحيفة، أو مقال في مجلة، أو تدوينة، أو عرض أكاديمي.",
        "Acquire Digital License →": "احصل على ترخيص رقمي ←",
        "Books, Campaigns & Exclusives": "كتب وحملات وأعمال حصرية",
        "Custom & Syndication Rights": "حقوق مخصصة وحقوق التوزيع",
        "Need recurring syndication, book anthology rights, or an exclusive commissioned editorial cartoon tailored to your publication's upcoming issue?": "هل تحتاج إلى توزيع صحفي منتظم، أو حقوق نشر في كتاب جماعي، أو رسم كاريكاتير حصري بتكليف خاص لعددك القادم؟",
        "Inquire for Custom Rights": "استفسر عن الحقوق المخصصة",

        // About
        "About": "عني",
        "Book Contributions": "المساهمات في الكتب",
        "Contributing cartoonist in collective anthologies published by Tecknaruppropet:": "رسام مشارك في كتب جماعية صادرة عن Tecknaruppropet:",
        "Publications & Networks": "المنشورات والشبكات",
        "Swedish Newspapers": "صحف سويدية",
        "Anti-War Satirical Publication": "مطبوعة ساخرة مناهضة للحرب",
        "Member": "عضو",
        "Get in Touch": "تواصل معي",
        "Contact": "التواصل",
        "For editorial commissions, syndication, or licensing inquiries, send a message directly below:": "لطلبات الرسم بتكليف، أو التوزيع الصحفي، أو استفسارات الترخيص، أرسل رسالة مباشرة من هنا:",
        "Name": "الاسم",
        "Email": "البريد الإلكتروني",
        "Message": "الرسالة",
        "Send Message": "إرسال الرسالة",
        "Sending...": "جارٍ الإرسال...",
        "Your name": "اسمك",
        "Write your message...": "اكتب رسالتك...",
        "Location:": "الموقع:",
        "Gothenburg, Sweden": "غوتنبرغ، السويد",
        "Email:": "البريد الإلكتروني:",
        "Copy": "نسخ",
        "Copied ✓": "تم النسخ ✓",
        "Thank you! Your message has been sent.": "شكراً لك! تم إرسال رسالتك.",
        "Unable to send right now. Please email contact@ahmadqaddura.com directly.": "تعذّر الإرسال حالياً. يُرجى المراسلة مباشرة على contact@ahmadqaddura.com.",
        "The request took too long. Please try again or email contact@ahmadqaddura.com directly.": "استغرق الطلب وقتاً طويلاً. حاول مجدداً أو راسلنا مباشرة على contact@ahmadqaddura.com.",
        "Connection error. Please email contact@ahmadqaddura.com directly.": "خطأ في الاتصال. يُرجى المراسلة مباشرة على contact@ahmadqaddura.com.",

        // 404
        "Error 404": "خطأ 404",
        "Page Not Found": "الصفحة غير موجودة",
        "The cartoon or page you are looking for may have moved or no longer exists. Explore the latest editorial cartoons in the gallery.": "ربما نُقل الرسم أو الصفحة التي تبحث عنها أو لم تعد موجودة. تصفّح أحدث الرسومات في المعرض.",
        "Browse Gallery →": "تصفّح المعرض ←",
        "Go to Home": "إلى الرئيسية",

        // Cartoon page
        "← Back to Gallery": "→ العودة إلى المعرض",
        "← Newer": "→ الأحدث",
        "Older →": "الأقدم ←",
        "Loading cartoon...": "جارٍ تحميل الرسم...",
        "Unable to load cartoon.": "تعذّر تحميل الرسم.",
        "More from the Gallery": "المزيد من المعرض",
        "See all": "عرض الكل",
        "Click image to zoom": "اضغط على الصورة لتكبيرها",
        "Click to zoom": "اضغط للتكبير",
        "Close zoom": "إغلاق التكبير",
        "Zoomed cartoon": "الرسم مكبّراً",
        "Share :": "مشاركة:",
        "Share:": "مشاركة:",
        "Copy Link": "نسخ الرابط",
        "Share…": "مشاركة…",
        "Purchase / License Cartoon →": "شراء / ترخيص الرسم ←",
        "Purchase / License →": "شراء / ترخيص ←",
        "Previous": "السابق",
        "Next": "التالي",
        "Close": "إغلاق",
        "Cartoon": "رسم",
        "Store & Licensing": "المتجر والترخيص",
        "Read More →": "اقرأ المزيد ←",
        "1 photo": "صورة واحدة",
        "Share this cartoon": "شارك هذا الرسم",
        "Share this story": "شارك هذه القصة",
        "Share on WhatsApp": "مشاركة على واتساب",
        "Share on X": "مشاركة على X",
        "Share on Facebook": "مشاركة على فيسبوك",
        "Copy direct link": "نسخ الرابط المباشر",
        "More share options": "خيارات مشاركة أخرى",
        "Zoom photo": "تكبير الصورة",
        "Zoomed photo": "الصورة مكبّرة",
        "Previous photo": "الصورة السابقة",
        "Next photo": "الصورة التالية",
        "← All Press & Projects": "→ كل الصحافة والمشاريع",
        "More Press & Projects": "المزيد من الصحافة والمشاريع"
    };

    function norm(s) { return String(s).replace(/\s+/g, " ").trim(); }

    // Arabic counted nouns: [one, two, 3-10, 11+]
    function count(n, forms) {
        n = parseInt(n, 10);
        if (n === 1) return forms[0];
        if (n === 2) return forms[1];
        if (n >= 3 && n <= 10) return n + " " + forms[2];
        return n + " " + forms[3];
    }

    var PATTERNS = [
        // "2 December 2026" / "December 2026"
        [/^(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})$/, function (m) { return m[1] + " " + MONTHS_AR[m[2]] + " " + m[3]; }],
        [/^(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})$/, function (m) { return MONTHS_AR[m[1]] + " " + m[2]; }],
        [/^(\d+) works$/, function (m) { return count(m[1], ["عمل واحد", "عملان", "أعمال", "عملاً"]); }],
        [/^(\d+) entries$/, function (m) { return count(m[1], ["نتيجة واحدة", "نتيجتان", "نتائج", "نتيجة"]); }],
        [/^(\d+)–(\d+) of (\d+)$/, function (m) { return m[1] + "–" + m[2] + " من " + m[3]; }],
        [/^Gallery — (.+)$/, function (m) { return "المعرض — " + m[1]; }],
        [/^(\d+) designs?(?: • (.+))?$/, function (m) {
            var n = count(m[1], ["تصميم واحد", "تصميمان", "تصاميم", "تصميماً"]);
            if (!m[2]) return n;
            var rest = m[2]
                .replace(/^From (.+)$/, "ابتداءً من $1")
                .replace(/^Printed & shipped worldwide by Fourthwall$/, "تطبعها وتشحنها Fourthwall إلى كل أنحاء العالم");
            return n + " • " + rest;
        }],
        [/^(• )?(\d+) photos$/, function (m) { return (m[1] || "") + count(m[2], ["صورة واحدة", "صورتان", "صور", "صورة"]); }],
        [/^Zoom cartoon: (.+)$/, function (m) { return "تكبير الرسم: " + m[1]; }],
        [/^Zoom image: (.+)$/, function (m) { return "تكبير الصورة: " + m[1]; }],
        [/^View on (.+) ↗$/, function (m) { return "عرض على " + m[1] + " ↗"; }],
        [/^Page (\d+)$/, function (m) { return "الصفحة " + m[1]; }],
        [/^(.+) — Cartoon by Ahmad Qaddura$/, function (m) { return m[1] + " — رسم أحمد قدورة"; }]
    ];

    function translate(text) {
        var key = norm(text);
        if (!key) return null;
        if (Object.prototype.hasOwnProperty.call(DICT, key)) return DICT[key];
        for (var i = 0; i < PATTERNS.length; i++) {
            var m = PATTERNS[i][0].exec(key);
            if (m) return PATTERNS[i][1] ? PATTERNS[i][1](m) : null;
        }
        return null;
    }

    var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, CODE: 1, PRE: 1, NOSCRIPT: 1 };
    var ATTRS = ["placeholder", "aria-label", "title", "alt"];

    function inSkippedArea(el) {
        for (var n = el; n && n.nodeType === 1; n = n.parentNode) {
            if (SKIP_TAGS[n.tagName] || n.hasAttribute("data-no-i18n")) return true;
        }
        return false;
    }

    function translateTextNode(node) {
        var parent = node.parentNode;
        if (!parent || parent.nodeType !== 1 || inSkippedArea(parent)) return;
        var raw = node.nodeValue;
        var t = translate(raw);
        if (t != null && t !== norm(raw)) {
            var lead = raw.match(/^\s*/)[0];
            var trail = raw.match(/\s*$/)[0];
            node.nodeValue = lead + t + trail;
        }
    }

    function translateElement(el) {
        if (el.nodeType !== 1) return;
        if (el.tagName === "TEXTAREA" ? inSkippedArea(el.parentNode) : inSkippedArea(el)) return;
        if (el.hasAttribute("data-ar")) {
            var ar = el.getAttribute("data-ar");
            if (ar && el.textContent !== ar) el.textContent = ar;
        }
        for (var i = 0; i < ATTRS.length; i++) {
            var a = ATTRS[i];
            var arAttr = el.getAttribute("data-ar-" + a);
            if (arAttr) {
                if (el.getAttribute(a) !== arAttr) el.setAttribute(a, arAttr);
                continue;
            }
            var v = el.getAttribute(a);
            if (v) {
                var t = translate(v);
                if (t != null && t !== v) el.setAttribute(a, t);
            }
        }
    }

    function translateTree(rootEl) {
        if (!rootEl) return;
        if (rootEl.nodeType === 3) { translateTextNode(rootEl); return; }
        if (rootEl.nodeType !== 1) return;
        translateElement(rootEl);
        var els = rootEl.querySelectorAll("*");
        for (var i = 0; i < els.length; i++) translateElement(els[i]);
        var walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, null);
        var nodes = [];
        while (walker.nextNode()) nodes.push(walker.currentNode);
        for (var j = 0; j < nodes.length; j++) translateTextNode(nodes[j]);
    }

    function translateTitle() {
        var meta = document.querySelector('meta[name="aq:title-ar"]');
        if (meta && meta.content) { document.title = meta.content; return; }
        var parts = document.title.split(" — ");
        var out = parts.map(function (p) { return translate(p) || p; });
        document.title = out.join(" — ");
    }

    // Language switch in the top corner of the header: "عربي | English".
    // Both words keep their place on both versions; the current language
    // is shown in dark ink, the other one is a link to the same page.
    function addToggle() {
        var header = document.querySelector("header");
        if (!header || header.querySelector(".lang-switch")) return;
        var box = document.createElement("div");
        box.className = "lang-switch";
        box.setAttribute("dir", "ltr");
        box.setAttribute("data-no-i18n", "");
        box.setAttribute("role", "navigation");
        box.setAttribute("aria-label", isAr ? "اللغة" : "Language");

        function item(code, label, labelLang) {
            var current = code === lang;
            var el = document.createElement(current ? "span" : "a");
            el.className = "lang-opt lang-opt-" + code + (current ? " is-current" : "");
            el.setAttribute("lang", labelLang);
            el.setAttribute("hreflang", labelLang);
            el.textContent = label;
            if (current) {
                el.setAttribute("aria-current", "true");
            } else {
                el.href = counterpartUrl(code);
            }
            return el;
        }
        var sep = document.createElement("span");
        sep.className = "lang-sep";
        sep.setAttribute("aria-hidden", "true");
        box.appendChild(item("ar", "عربي", "ar"));
        box.appendChild(sep);
        box.appendChild(item("en", "English", "en"));
        header.appendChild(box);
    }

    function setLang(next) {
        location.href = counterpartUrl(next);
    }

    function showActiveMenuItem() {
        var active = document.querySelector(".nav-bar nav a.active");
        var nav = active && active.parentNode;
        if (!nav || nav.scrollWidth <= nav.clientWidth) return;
        var a = active.getBoundingClientRect(), b = nav.getBoundingClientRect();
        if (a.left < b.left || a.right > b.right) {
            nav.scrollLeft += (a.left + a.width / 2) - (b.left + b.width / 2);
        }
    }

    // Phones: when the menu row is wider than the screen, arrows at its
    // edges show that more sections are there, and scroll the row
    function setupMenuArrows() {
        var nav = document.querySelector(".nav-bar nav");
        var holder = nav && nav.parentNode;
        if (!nav || holder.querySelector(".nav-arrow")) return;

        function arrow(side) {
            var b = document.createElement("button");
            b.type = "button";
            b.className = "nav-arrow nav-arrow-" + side;
            b.setAttribute("data-no-i18n", "");
            b.setAttribute("aria-label", isAr ? (side === "left" ? "أقسام أخرى إلى اليسار" : "أقسام أخرى إلى اليمين")
                                              : (side === "left" ? "More sections to the left" : "More sections to the right"));
            b.innerHTML = side === "left"
                ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>'
                : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>';
            b.addEventListener("click", function () {
                var step = Math.max(120, nav.clientWidth * 0.6);
                nav.scrollBy({ left: side === "left" ? -step : step, behavior: "smooth" });
            });
            holder.appendChild(b);
            return b;
        }
        var left = arrow("left");
        var right = arrow("right");

        function update() {
            var box = nav.getBoundingClientRect();
            var items = nav.children;
            var hiddenLeft = false, hiddenRight = false;
            for (var i = 0; i < items.length; i++) {
                var r = items[i].getBoundingClientRect();
                if (r.left < box.left - 1) hiddenLeft = true;
                if (r.right > box.right + 1) hiddenRight = true;
            }
            left.classList.toggle("show", hiddenLeft);
            right.classList.toggle("show", hiddenRight);
        }
        nav.addEventListener("scroll", update, { passive: true });
        window.addEventListener("resize", update);
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(update);
        update();
    }

    function start() {
        addToggle();
        showActiveMenuItem();
        setupMenuArrows();
        if (!isAr) return;
        translateTitle();
        translateTree(document.body);
        var observer = new MutationObserver(function (records) {
            observer.disconnect();
            for (var i = 0; i < records.length; i++) {
                var r = records[i];
                if (r.type === "characterData") translateTextNode(r.target);
                else if (r.type === "attributes") translateElement(r.target);
                else for (var j = 0; j < r.addedNodes.length; j++) translateTree(r.addedNodes[j]);
            }
            observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
        });
        observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
    else start();

    // Helpers for the page scripts
    window.AQ_I18N = {
        lang: lang,
        isAr: isAr,
        t: function (s) { return isAr ? (translate(s) || s) : s; },
        // Arabic field if present, else English
        pick: function (obj, field) {
            if (!obj) return "";
            if (isAr) {
                var v = obj[field + "_ar"];
                if (Array.isArray(v) ? v.length : (v && String(v).trim())) return v;
            }
            return obj[field];
        },
        // Prefix for links to this site's pages in the visitor's language
        sitePrefix: isAr ? "ar/" : "",
        monthName: function (num) {
            var en = MONTH_NUM[num] || num;
            return isAr ? (MONTHS_AR[en] || en) : en;
        },
        setLang: setLang
    };
})();
