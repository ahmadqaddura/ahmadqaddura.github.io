(function () {
    if (location.pathname.toLowerCase().includes("admin")) return;

    const GA_ID = "G-ZJ3LW0D1SC";
    const CONSENT_KEY = "aq_ga_consent";
    let gaLoaded = false;

    function isAr() {
        const html = document.documentElement;
        return html.lang === "ar" || html.dir === "rtl" || html.classList.contains("lang-ar");
    }

    function loadGA() {
        if (gaLoaded) return;
        gaLoaded = true;
        window.dataLayer = window.dataLayer || [];
        function gtag() { window.dataLayer.push(arguments); }
        window.gtag = gtag;
        gtag("js", new Date());
        gtag("config", GA_ID, { anonymize_ip: true });

        const s = document.createElement("script");
        s.async = true;
        s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(GA_ID);
        document.head.appendChild(s);
    }

    function getConsent() {
        try {
            return localStorage.getItem(CONSENT_KEY);
        } catch (e) {
            return null;
        }
    }

    function setConsent(val) {
        try {
            localStorage.setItem(CONSENT_KEY, val);
        } catch (e) {}
    }

    function showBanner() {
        if (document.getElementById("aq-cookie-banner")) return;
        const ar = isAr();
        const text = ar
            ? "يستخدم هذا الموقع ملفات تعريف الارتباط (Google Analytics) لمعرفة عدد الزوار وتحسين التجربة فقط، بدون أي إعلانات."
            : "This site uses Google Analytics cookies to understand visitor traffic. No ads or cross-site tracking.";
        const acceptLabel = ar ? "موافق" : "Accept";
        const declineLabel = ar ? "رفض" : "Decline";

        const bar = document.createElement("div");
        bar.id = "aq-cookie-banner";
        bar.className = "cookie-banner";
        bar.setAttribute("role", "region");
        bar.setAttribute("aria-label", ar ? "إعدادات ملفات تعريف الارتباط" : "Cookie consent");
        bar.setAttribute("data-no-i18n", "");
        bar.innerHTML =
            '<p class="cookie-banner-text">' + text + '</p>' +
            '<div class="cookie-banner-actions">' +
                '<button type="button" class="cookie-btn cookie-btn-decline" id="aq-cookie-decline">' + declineLabel + '</button>' +
                '<button type="button" class="cookie-btn cookie-btn-accept" id="aq-cookie-accept">' + acceptLabel + '</button>' +
            '</div>';

        document.body.appendChild(bar);
        requestAnimationFrame(function () {
            bar.classList.add("visible");
        });

        function dismiss() {
            bar.classList.remove("visible");
            setTimeout(function () {
                if (bar.parentNode) bar.parentNode.removeChild(bar);
            }, 220);
        }

        bar.querySelector("#aq-cookie-accept").addEventListener("click", function () {
            setConsent("accepted");
            loadGA();
            dismiss();
        });

        bar.querySelector("#aq-cookie-decline").addEventListener("click", function () {
            setConsent("declined");
            dismiss();
        });
    }

    window.aqOpenCookieSettings = showBanner;

    const existing = getConsent();
    if (existing === "accepted") {
        loadGA();
    } else if (existing !== "declined") {
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", showBanner);
        } else {
            showBanner();
        }
    }
})();
