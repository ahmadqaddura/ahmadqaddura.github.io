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

    // 3. Top-left header Store Launcher button + dropdown panel (Official Store + Redbubble)
    function initStoreLauncher() {
        if (document.getElementById("aq-store-launcher")) return;
        const header = document.querySelector("header");
        if (!header) return;

        const html = document.documentElement;
        const isAr = html.lang === "ar" || html.dir === "rtl" || html.classList.contains("lang-ar");
        const storePageHref = isAr ? "/ar/store.html" : "/store.html";

        const label = isAr ? "المتاجر" : "Shop";
        const heading = isAr ? "المتاجر الرسمية" : "Official Shops";
        const fwTitle = isAr ? "المتجر الرسمي" : "Official Store";
        const fwSub = "shop.ahmadqaddura.com";
        const rbTitle = "Redbubble";
        const rbSub = isAr ? "ملصقات، أكواب، بوسترات وFan Art" : "Stickers, mugs, posters & Fan Art";
        const allText = isAr ? "صفحة المتجر بالموقع ←" : "View Store page →";
        const ariaLabel = isAr ? "فتح قائمة المتاجر" : "Open stores menu";

        const wrap = document.createElement("div");
        wrap.id = "aq-store-launcher";
        wrap.className = "store-launcher";
        wrap.setAttribute("data-no-i18n", "");
        wrap.innerHTML =
            '<button type="button" class="store-launcher-btn" id="aq-sl-btn" aria-expanded="false" aria-controls="aq-sl-panel" aria-label="' + ariaLabel + '">' +
                '<svg class="sl-dots" viewBox="0 0 16 16" aria-hidden="true">' +
                    '<circle cx="3" cy="3" r="1.35"/><circle cx="8" cy="3" r="1.35"/><circle cx="13" cy="3" r="1.35"/>' +
                    '<circle cx="3" cy="8" r="1.35"/><circle cx="8" cy="8" r="1.35"/><circle cx="13" cy="8" r="1.35"/>' +
                    '<circle cx="3" cy="13" r="1.35"/><circle cx="8" cy="13" r="1.35"/><circle cx="13" cy="13" r="1.35"/>' +
                '</svg>' +
                '<span>' + label + '</span>' +
            '</button>' +
            '<div class="store-launcher-panel" id="aq-sl-panel" role="menu" aria-hidden="true">' +
                '<div class="sl-heading">' + heading + '</div>' +
                '<a href="https://shop.ahmadqaddura.com" target="_blank" rel="noopener" class="sl-item" role="menuitem">' +
                    '<span class="sl-badge sl-badge-fw" aria-hidden="true">' +
                        '<svg viewBox="0 0 24 24"><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>' +
                    '</span>' +
                    '<span class="sl-text">' +
                        '<span class="sl-title">' + fwTitle + '</span>' +
                        '<span class="sl-sub" dir="ltr">' + fwSub + '</span>' +
                    '</span>' +
                '</a>' +
                '<a href="https://www.redbubble.com/people/ahmadqaddura/shop" target="_blank" rel="noopener" class="sl-item" role="menuitem">' +
                    '<span class="sl-badge sl-badge-rb" aria-hidden="true">' +
                        '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 15.5v-7h3a2 2 0 0 1 0 4h-3m3 0 2.5 3"/></svg>' +
                    '</span>' +
                    '<span class="sl-text">' +
                        '<span class="sl-title">' + rbTitle + '</span>' +
                        '<span class="sl-sub">' + rbSub + '</span>' +
                    '</span>' +
                '</a>' +
                '<div class="sl-foot">' +
                    '<a href="' + storePageHref + '" class="sl-all-link">' + allText + '</a>' +
                '</div>' +
            '</div>';

        header.appendChild(wrap);

        const btn = wrap.querySelector("#aq-sl-btn");
        const panel = wrap.querySelector("#aq-sl-panel");

        function setOpen(open) {
            wrap.classList.toggle("is-open", open);
            btn.setAttribute("aria-expanded", open ? "true" : "false");
            panel.setAttribute("aria-hidden", open ? "false" : "true");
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
        initStoreLauncher();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();

