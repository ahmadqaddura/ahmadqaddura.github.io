(function () {
    if (location.pathname.toLowerCase().includes("admin")) return;

    const prefersReduced =
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // 1. Sticky frosted nav-bar elevation & translucency only once docked at top
    function initStickyNav() {
        const nav = document.querySelector(".nav-bar");
        if (!nav) return;
        const header = document.querySelector("header");
        let ticking = false;
        function update() {
            const threshold = header ? Math.max(header.offsetHeight - 4, 24) : 48;
            nav.classList.toggle("is-scrolled", window.scrollY >= threshold);
            ticking = false;
        }
        window.addEventListener("scroll", function () {
            if (!ticking) {
                ticking = true;
                requestAnimationFrame(update);
            }
        }, { passive: true });
        window.addEventListener("resize", update, { passive: true });
        update();
    }

    // 2. Smooth editorial scroll-reveal for cards & media (including dynamically rendered grids)
    const REVEAL_SELECTOR = [
        ".art-card",
        ".rb-card",
        ".shop-card",
        ".collection-card",
        ".product-card",
        ".platform-card",
        ".project-card",
        ".store-box",
        ".story-shop-card",
        ".story-figure",
        ".story-cover-fig",
        ".contact-card",
        ".store-notice",
        ".support-card",
        ".cartoon-stage",
        ".more-item",
        ".artist-portrait"
    ].join(",");

    function initScrollReveal() {
        if (prefersReduced || !("IntersectionObserver" in window)) return;

        const pending = new Set();

        function revealEl(el) {
            el.classList.add("is-visible");
            pending.delete(el);
            io.unobserve(el);
        }

        const io = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting || entry.boundingClientRect.top < window.innerHeight) {
                        revealEl(entry.target);
                    }
                });
            },
            { rootMargin: "0px 0px 100px 0px", threshold: 0.01 }
        );

        // Passive scroll/resize sweep guarantees NO element can ever stay stuck hidden
        let sweepScheduled = false;
        function sweepVisible() {
            sweepScheduled = false;
            const cutoff = window.innerHeight + 80;
            pending.forEach(function (el) {
                if (!el.isConnected) {
                    pending.delete(el);
                    return;
                }
                const rect = el.getBoundingClientRect();
                if (rect.top <= cutoff) {
                    revealEl(el);
                }
            });
        }
        function scheduleSweep() {
            if (!sweepScheduled && pending.size > 0) {
                sweepScheduled = true;
                requestAnimationFrame(sweepVisible);
            }
        }
        window.addEventListener("scroll", scheduleSweep, { passive: true });
        window.addEventListener("resize", scheduleSweep, { passive: true });

        function registerNodes(root) {
            const nodes = root.querySelectorAll ? root.querySelectorAll(REVEAL_SELECTOR) : [];
            let batchIdx = 0;
            nodes.forEach(function (el) {
                if (el.dataset.aqMotionInit) return;
                el.dataset.aqMotionInit = "1";

                const rect = el.getBoundingClientRect();
                const inInitialView = rect.top < window.innerHeight * 0.98;
                el.classList.add("aq-reveal");
                const delay = Math.min(batchIdx, 4) * 48;
                el.style.setProperty("--aq-delay", delay + "ms");
                batchIdx++;

                if (inInitialView) {
                    requestAnimationFrame(function () {
                        requestAnimationFrame(function () {
                            el.classList.add("is-visible");
                        });
                    });
                } else {
                    pending.add(el);
                    io.observe(el);
                }
            });
            scheduleSweep();
        }

        registerNodes(document);

        // Watch for JS-rendered grids (latest cartoons, gallery masonry, store collections, shop preview)
        const mo = new MutationObserver(function (mutations) {
            for (let i = 0; i < mutations.length; i++) {
                if (mutations[i].addedNodes && mutations[i].addedNodes.length) {
                    registerNodes(document);
                    break;
                }
            }
        });
        const main = document.querySelector("main") || document.body;
        mo.observe(main, { childList: true, subtree: true });
    }

    // 3. Fixed corner Shop button that expands into Official Store (burgundy) + Redbubble (red)
    function initShopFab() {
        if (document.getElementById("aq-shop-fab")) return;
        const html = document.documentElement;
        const isAr = html.lang === "ar" || html.dir === "rtl" || html.classList.contains("lang-ar");

        const triggerText = isAr ? "المتجر" : "Shop";
        const storeText = isAr ? "المتجر الرسمي ←" : "Official Store →";
        const rbText = isAr ? "Redbubble ←" : "Redbubble →";
        const ariaLabel = isAr ? "فتح روابط المتاجر" : "Open store links";

        const wrap = document.createElement("div");
        wrap.id = "aq-shop-fab";
        wrap.className = "shop-fab";
        wrap.setAttribute("data-no-i18n", "");
        wrap.innerHTML =
            '<div class="shop-fab-menu" id="aq-shop-fab-menu" aria-hidden="true">' +
                '<a href="https://shop.ahmadqaddura.com" target="_blank" rel="noopener" class="shop-fab-link shop-fab-store">' +
                    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>' +
                    '<span>' + storeText + '</span>' +
                '</a>' +
                '<a href="https://www.redbubble.com/people/ahmadqaddura/shop" target="_blank" rel="noopener" class="shop-fab-link shop-fab-rb">' +
                    '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.5 15.5v-7h3a2 2 0 0 1 0 4h-3m3 0 2.5 3"/></svg>' +
                    '<span>' + rbText + '</span>' +
                '</a>' +
            '</div>' +
            '<button type="button" class="shop-fab-trigger" id="aq-shop-fab-btn" aria-expanded="false" aria-controls="aq-shop-fab-menu" aria-label="' + ariaLabel + '">' +
                '<svg class="shop-fab-bag" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>' +
                '<span>' + triggerText + '</span>' +
                '<svg class="shop-fab-chev" viewBox="0 0 24 24" aria-hidden="true"><polyline points="18 15 12 9 6 15"/></svg>' +
            '</button>';

        document.body.appendChild(wrap);

        const btn = wrap.querySelector("#aq-shop-fab-btn");
        const menu = wrap.querySelector("#aq-shop-fab-menu");

        function setOpen(open) {
            wrap.classList.toggle("is-open", open);
            btn.setAttribute("aria-expanded", open ? "true" : "false");
            menu.setAttribute("aria-hidden", open ? "false" : "true");
        }

        btn.addEventListener("click", function (e) {
            e.stopPropagation();
            setOpen(!wrap.classList.contains("is-open"));
        });

        document.addEventListener("click", function (e) {
            if (wrap.classList.contains("is-open") && !wrap.contains(e.target)) {
                setOpen(false);
            }
        });

        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && wrap.classList.contains("is-open")) {
                setOpen(false);
                btn.focus();
            }
        });
    }

    function boot() {
        initStickyNav();
        initScrollReveal();
        initShopFab();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
