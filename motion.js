(function () {
    if (location.pathname.toLowerCase().includes("admin")) return;

    const prefersReduced =
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // 1. Sticky frosted nav-bar elevation & translucency only once docked at top
    function initStickyNav() {
        const nav = document.querySelector(".nav-bar");
        if (!nav) return;
        const header = document.querySelector("header");
        const topbar = document.getElementById("aq-topbar");
        let ticking = false;
        function update() {
            const topH = topbar ? topbar.offsetHeight : 0;
            const headH = header ? header.offsetHeight : 0;
            const threshold = Math.max(topH + headH - 4, 24);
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
        ".alqam-home-card",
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

    // 3. Top Black Utility Bar (Desktop + Mobile) & Mobile-Only Hamburger Side Drawer
    function initTopBarAndDrawer() {
        if (document.getElementById("aq-topbar")) return;
        const header = document.querySelector("header");
        if (!header) return;

        const html = document.documentElement;
        const isAr = html.lang === "ar" || html.dir === "rtl" || html.classList.contains("lang-ar");
        const storePageHref = isAr ? "/ar/store.html" : "/store.html";
        const aboutHref = isAr ? "/ar/about.html" : "/about.html";
        const galleryHref = isAr ? "/ar/gallery.html" : "/gallery.html";

        const otherCode = isAr ? "en" : "ar";
        const otherLabel = isAr ? "English" : "عربي";
        const otherHref = (window.AQ_I18N && window.AQ_I18N.counterpartUrl)
            ? window.AQ_I18N.counterpartUrl(otherCode)
            : (isAr ? "/" : "/ar/");

        const heading = isAr ? "المتاجر الرسمية" : "Official Shops";
        const fwTitle = isAr ? "المتجر الرسمي" : "Official Store";
        const fwSub = "shop.ahmadqaddura.com";
        const rbTitle = "Redbubble";
        const rbSub = isAr ? "ملصقات، أكواب، بوسترات وFan Art" : "Stickers, mugs, posters & Fan Art";
        const alqamTitle = isAr ? "متجر علقم" : "Alqam Store";
        const alqamSub = isAr ? "ملصقات، أكواب ومنتجات علقم" : "Alqam merch, stickers & mugs";
        const allText = isAr ? "صفحة المتجر بالموقع ←" : "View Store page →";
        const searchPh = isAr ? "ابحث في الرسومات أو المواضيع..." : "Search cartoons, topics, or tags...";
        const searchAria = isAr ? "بحث في الرسومات" : "Search cartoons";
        const searchCloseAria = isAr ? "إغلاق البحث" : "Close search";
        const shopAria = isAr ? "فتح قائمة المتاجر" : "Open stores menu";
        const aboutAria = isAr ? "عن أحمد قدورة والتواصل" : "About Ahmad Qaddura & Contact";
        const menuAria = isAr ? "فتح القائمة" : "Open navigation menu";
        const closeAria = isAr ? "إغلاق القائمة" : "Close menu";

        // A) Black Top Utility Bar (replaces the old thin red top border)
        const bar = document.createElement("div");
        bar.id = "aq-topbar";
        bar.className = "aq-topbar";
        bar.setAttribute("dir", "ltr");
        bar.setAttribute("data-no-i18n", "");
        bar.innerHTML =
            '<div class="aq-topbar-inner">' +
                '<div class="aq-topbar-left">' +
                    '<div class="store-launcher" id="aq-store-launcher">' +
                        '<button type="button" class="store-launcher-btn" id="aq-sl-btn" aria-expanded="false" aria-controls="aq-sl-panel" aria-label="' + shopAria + '">' +
                            '<svg class="sl-dots" viewBox="0 0 16 16" aria-hidden="true">' +
                                '<circle cx="3" cy="3" r="1.4"/><circle cx="8" cy="3" r="1.4"/><circle cx="13" cy="3" r="1.4"/>' +
                                '<circle cx="3" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="13" cy="8" r="1.4"/>' +
                                '<circle cx="3" cy="13" r="1.4"/><circle cx="8" cy="13" r="1.4"/><circle cx="13" cy="13" r="1.4"/>' +
                            '</svg>' +
                            '<span class="sl-btn-label">Shop</span>' +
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
                            '<a href="https://www.redbubble.com/people/qaddura" target="_blank" rel="noopener" class="sl-item" role="menuitem">' +
                                '<span class="sl-badge sl-badge-alqam" aria-hidden="true">' +
                                    '<img src="/alqam-icon.webp" alt="" width="38" height="38">' +
                                '</span>' +
                                '<span class="sl-text">' +
                                    '<span class="sl-title">' + alqamTitle + '</span>' +
                                    '<span class="sl-sub">' + alqamSub + '</span>' +
                                '</span>' +
                            '</a>' +
                            '<div class="sl-foot">' +
                                '<a href="' + storePageHref + '" class="sl-all-link">' + allText + '</a>' +
                            '</div>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
                '<div class="aq-topbar-right">' +
                    '<div class="aq-search-box" id="aq-search-box">' +
                        '<button type="button" class="aq-tb-icon-btn" id="aq-search-toggle" aria-expanded="false" aria-controls="aq-search-form" aria-label="' + searchAria + '">' +
                            '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><line x1="20" y1="20" x2="16.5" y2="16.5"/></svg>' +
                        '</button>' +
                        '<form class="aq-search-form" id="aq-search-form" role="search">' +
                            '<svg class="aq-search-pill-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><line x1="20" y1="20" x2="16.5" y2="16.5"/></svg>' +
                            '<input type="search" id="aq-search-input" class="aq-search-input" placeholder="' + searchPh + '" aria-label="' + searchAria + '" dir="' + (isAr ? 'rtl' : 'ltr') + '">' +
                            '<button type="button" class="aq-search-close" id="aq-search-close" aria-label="' + searchCloseAria + '">' +
                                '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>' +
                            '</button>' +
                        '</form>' +
                    '</div>' +
                    '<a href="' + otherHref + '" class="aq-tb-lang aq-tb-lang-' + otherCode + '" lang="' + otherCode + '" hreflang="' + otherCode + '">' + otherLabel + '</a>' +
                    '<a href="' + aboutHref + '" class="aq-tb-avatar" aria-label="' + aboutAria + '" title="' + aboutAria + '">' +
                        '<img src="/about-portrait.webp?v=3" alt="Ahmad Qaddura" width="32" height="32">' +
                    '</a>' +
                '</div>' +
            '</div>';

        document.body.insertBefore(bar, document.body.firstChild);

        // Store Launcher toggle
        const slWrap = bar.querySelector("#aq-store-launcher");
        const slBtn = bar.querySelector("#aq-sl-btn");
        const slPanel = bar.querySelector("#aq-sl-panel");

        function setShopOpen(open) {
            slWrap.classList.toggle("is-open", open);
            slBtn.setAttribute("aria-expanded", open ? "true" : "false");
            slPanel.setAttribute("aria-hidden", open ? "false" : "true");
        }

        // Inline Search toggle + close + submit
        const searchBox = bar.querySelector("#aq-search-box");
        const searchToggle = bar.querySelector("#aq-search-toggle");
        const searchForm = bar.querySelector("#aq-search-form");
        const searchInput = bar.querySelector("#aq-search-input");
        const searchClose = bar.querySelector("#aq-search-close");

        function setSearchOpen(open) {
            searchBox.classList.toggle("is-open", open);
            bar.classList.toggle("search-active", open);
            searchToggle.setAttribute("aria-expanded", open ? "true" : "false");
            if (open) {
                setShopOpen(false);
                setTimeout(function () { searchInput.focus(); }, 60);
            }
        }

        slBtn.addEventListener("click", function (e) {
            e.stopPropagation();
            const next = !slWrap.classList.contains("is-open");
            if (next) setSearchOpen(false);
            setShopOpen(next);
        });

        searchToggle.addEventListener("click", function (e) {
            e.stopPropagation();
            setSearchOpen(true);
        });

        searchClose.addEventListener("click", function (e) {
            e.stopPropagation();
            searchInput.value = "";
            setSearchOpen(false);
            searchToggle.focus();
        });

        searchForm.addEventListener("submit", function (e) {
            e.preventDefault();
            const q = searchInput.value.trim();
            if (!q) {
                location.href = galleryHref;
                return;
            }
            const pageSearch = document.getElementById("archive-search");
            if (pageSearch) {
                pageSearch.value = q;
                pageSearch.dispatchEvent(new Event("input", { bubbles: true }));
                setSearchOpen(false);
                pageSearch.scrollIntoView({ behavior: "smooth", block: "center" });
            } else {
                location.href = galleryHref + "?q=" + encodeURIComponent(q);
            }
        });

        // B) Desktop Nav Dropdowns (e.g., Alqam -> Alqam Arabic / Alqam English)
        const navDropdowns = Array.from(document.querySelectorAll(".nav-bar .nav-dropdown"));
        function closeAllNavDropdowns(except) {
            navDropdowns.forEach(function (dd) {
                if (dd === except) return;
                dd.classList.remove("is-open");
                const trig = dd.querySelector(".nav-drop-trigger");
                if (trig) trig.setAttribute("aria-expanded", "false");
            });
        }
        navDropdowns.forEach(function (dd) {
            const trig = dd.querySelector(".nav-drop-trigger");
            if (!trig) return;
            trig.addEventListener("click", function (e) {
                e.stopPropagation();
                const next = !dd.classList.contains("is-open");
                closeAllNavDropdowns(dd);
                dd.classList.toggle("is-open", next);
                trig.setAttribute("aria-expanded", next ? "true" : "false");
            });
        });

        // C) Mobile-only Hamburger button in <header> + Slide-Out Drawer
        const headerContainer = header.querySelector(".container");
        const navEl = document.querySelector(".nav-bar nav");
        const navChildren = navEl ? Array.from(navEl.children) : [];
        let drawerBackdrop = null;
        let menuBtn = null;

        function setDrawerOpen(open) {
            if (!drawerBackdrop || !menuBtn) return;
            drawerBackdrop.classList.toggle("is-open", open);
            drawerBackdrop.setAttribute("aria-hidden", open ? "false" : "true");
            menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
            document.body.style.overflow = open ? "hidden" : "";
        }

        if (headerContainer && navChildren.length) {
            menuBtn = document.createElement("button");
            menuBtn.type = "button";
            menuBtn.className = "aq-mob-menu-btn";
            menuBtn.id = "aq-mob-menu-btn";
            menuBtn.setAttribute("data-no-i18n", "");
            menuBtn.setAttribute("aria-expanded", "false");
            menuBtn.setAttribute("aria-controls", "aq-drawer");
            menuBtn.setAttribute("aria-label", menuAria);
            menuBtn.innerHTML =
                '<svg viewBox="0 0 24 24" aria-hidden="true">' +
                    '<line x1="3" y1="6" x2="21" y2="6"/>' +
                    '<line x1="3" y1="12" x2="21" y2="12"/>' +
                    '<line x1="3" y1="18" x2="21" y2="18"/>' +
                '</svg>';
            headerContainer.insertBefore(menuBtn, headerContainer.firstChild);

            drawerBackdrop = document.createElement("div");
            drawerBackdrop.className = "aq-drawer-backdrop";
            drawerBackdrop.id = "aq-drawer-backdrop";
            drawerBackdrop.setAttribute("aria-hidden", "true");
            drawerBackdrop.setAttribute("data-no-i18n", "");

            const drawer = document.createElement("aside");
            drawer.className = "aq-drawer";
            drawer.id = "aq-drawer";
            drawer.setAttribute("role", "dialog");
            drawer.setAttribute("aria-modal", "true");
            drawer.setAttribute("aria-label", menuAria);

            const drawerTop = document.createElement("div");
            drawerTop.className = "aq-drawer-top";
            drawerTop.innerHTML =
                '<span class="aq-drawer-brand">Ahmad Qaddura</span>' +
                '<button type="button" class="aq-drawer-close" id="aq-drawer-close" aria-label="' + closeAria + '">' +
                    '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>' +
                '</button>';

            const drawerNav = document.createElement("nav");
            drawerNav.className = "aq-drawer-nav";
            navChildren.forEach(function (child) {
                if (child.tagName === "A") {
                    const a = document.createElement("a");
                    a.href = child.getAttribute("href");
                    a.textContent = child.textContent;
                    if (child.classList.contains("active")) a.className = "active";
                    drawerNav.appendChild(a);
                } else if (child.classList.contains("nav-dropdown")) {
                    const group = document.createElement("div");
                    group.className = "aq-drawer-group";

                    const trig = child.querySelector(".nav-drop-trigger");
                    const label = document.createElement("div");
                    label.className = "aq-drawer-group-label" + (trig && trig.classList.contains("active") ? " active" : "");
                    if (trig) {
                        const clone = trig.cloneNode(true);
                        clone.querySelectorAll(".nav-drop-caret").forEach(function (c) { c.remove(); });
                        label.textContent = clone.textContent.trim();
                    }
                    group.appendChild(label);

                    const sub = document.createElement("div");
                    sub.className = "aq-drawer-sub";
                    const menu = child.querySelector(".nav-drop-menu");
                    if (menu) {
                        Array.from(menu.children).forEach(function (item) {
                            if (item.tagName === "A") {
                                const sa = document.createElement("a");
                                sa.href = item.getAttribute("href");
                                sa.textContent = item.textContent;
                                if (item.classList.contains("active")) sa.className = "active";
                                sub.appendChild(sa);
                            } else {
                                const sp = item.cloneNode(true);
                                sp.className = "aq-drawer-soon";
                                sub.appendChild(sp);
                            }
                        });
                    }
                    group.appendChild(sub);
                    drawerNav.appendChild(group);
                }
            });

            drawer.appendChild(drawerTop);
            drawer.appendChild(drawerNav);
            drawerBackdrop.appendChild(drawer);
            document.body.appendChild(drawerBackdrop);

            menuBtn.addEventListener("click", function (e) {
                e.stopPropagation();
                setShopOpen(false);
                setSearchOpen(false);
                closeAllNavDropdowns(null);
                setDrawerOpen(true);
            });
            drawerTop.querySelector("#aq-drawer-close").addEventListener("click", function () {
                setDrawerOpen(false);
            });
            drawerBackdrop.addEventListener("click", function (e) {
                if (e.target === drawerBackdrop) setDrawerOpen(false);
            });
        }

        document.addEventListener("click", function (e) {
            if (slWrap.classList.contains("is-open") && !slWrap.contains(e.target)) {
                setShopOpen(false);
            }
            if (searchBox.classList.contains("is-open") && !searchBox.contains(e.target)) {
                setSearchOpen(false);
            }
            navDropdowns.forEach(function (dd) {
                if (dd.classList.contains("is-open") && !dd.contains(e.target)) {
                    dd.classList.remove("is-open");
                    const trig = dd.querySelector(".nav-drop-trigger");
                    if (trig) trig.setAttribute("aria-expanded", "false");
                }
            });
        });

        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape") {
                if (slWrap.classList.contains("is-open")) { setShopOpen(false); slBtn.focus(); }
                if (searchBox.classList.contains("is-open")) { setSearchOpen(false); searchToggle.focus(); }
                if (drawerBackdrop && drawerBackdrop.classList.contains("is-open")) { setDrawerOpen(false); menuBtn.focus(); }
                closeAllNavDropdowns(null);
            }
        });
    }

    function boot() {
        initTopBarAndDrawer();
        initStickyNav();
        initScrollReveal();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();


