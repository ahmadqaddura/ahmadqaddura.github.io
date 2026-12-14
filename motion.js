(function () {
    if (location.pathname.toLowerCase().includes("admin")) return;

    const prefersReduced =
        window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // 1. Sticky frosted nav-bar elevation on scroll
    function initStickyNav() {
        const nav = document.querySelector(".nav-bar");
        if (!nav) return;
        let ticking = false;
        function update() {
            nav.classList.toggle("is-scrolled", window.scrollY > 18);
            ticking = false;
        }
        window.addEventListener("scroll", function () {
            if (!ticking) {
                ticking = true;
                requestAnimationFrame(update);
            }
        }, { passive: true });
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

        const io = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        io.unobserve(entry.target);
                    }
                });
            },
            { rootMargin: "0px 0px -32px 0px", threshold: 0.04 }
        );

        function registerNodes(root) {
            const nodes = root.querySelectorAll ? root.querySelectorAll(REVEAL_SELECTOR) : [];
            let batchIdx = 0;
            nodes.forEach(function (el) {
                if (el.dataset.aqMotionInit) return;
                el.dataset.aqMotionInit = "1";

                const rect = el.getBoundingClientRect();
                const inInitialView = rect.top < window.innerHeight * 0.96;
                el.classList.add("aq-reveal");
                const delay = Math.min(batchIdx, 5) * 55;
                el.style.setProperty("--aq-delay", delay + "ms");
                batchIdx++;

                if (inInitialView) {
                    requestAnimationFrame(function () {
                        requestAnimationFrame(function () {
                            el.classList.add("is-visible");
                        });
                    });
                } else {
                    io.observe(el);
                }

                // Safety net: never leave an element stuck hidden
                setTimeout(function () {
                    if (!el.classList.contains("is-visible")) {
                        const r = el.getBoundingClientRect();
                        if (r.top < window.innerHeight + 120) {
                            el.classList.add("is-visible");
                            io.unobserve(el);
                        }
                    }
                }, 900);
            });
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
