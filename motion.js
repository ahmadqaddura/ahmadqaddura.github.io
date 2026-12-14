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

    function boot() {
        initStickyNav();
        initScrollReveal();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
