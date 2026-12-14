(function () {
    const CONTACT_API = "https://cartooncontact.ahmadqaddura01.workers.dev";
    let modalEl = null;
    let currentTitle = "";
    let currentUrl = "";

    function isAr() {
        const html = document.documentElement;
        return html.lang === "ar" || html.dir === "rtl" || html.classList.contains("lang-ar");
    }

    function getCopy() {
        if (isAr()) {
            return {
                heading: "اطلب هذا التصميم مطبوعاً",
                sub: "هذا ليس شراءً فورياً — أرسل طلبك وسأرسل لك عبر البريد رابطاً مباشراً لطلب المنتج فور توفره.",
                productLabel: "نوع المنتج",
                products: [
                    { val: "T-Shirt", label: "تيشيرت" },
                    { val: "Hoodie / Sweatshirt", label: "هودي / سويتشيرت" },
                    { val: "Mug", label: "كوب" },
                    { val: "Poster / Print", label: "بوستر / لوحة" },
                    { val: "Sticker / Other", label: "ملصق / غير ذلك" },
                ],
                nameLabel: "الاسم",
                namePh: "اسمك",
                emailLabel: "البريد الإلكتروني",
                emailPh: "example@email.com",
                noteLabel: "ملاحظة اختيارية (المقاس، اللون، إلخ)",
                notePh: "مثلاً: تيشيرت أسود مقاس L...",
                submit: "إرسال الطلب",
                sending: "جارٍ الإرسال...",
                success: "تم إرسال طلبك بنجاح! سأرسل لك عبر البريد رابطاً مباشراً لطلب المنتج فور تجهيزه.",
                error: "تعذّر الإرسال حالياً. يُرجى المحاولة لاحقاً أو مراسلتنا على contact@ahmadqaddura.com.",
                close: "إغلاق",
            };
        }
        return {
            heading: "Request This Design Printed",
            sub: "No payment or obligation — submit your request and I'll email you a direct link to order the product once it's ready.",
            productLabel: "Product",
            products: [
                { val: "T-Shirt", label: "T-Shirt" },
                { val: "Hoodie / Sweatshirt", label: "Hoodie / Sweatshirt" },
                { val: "Mug", label: "Mug" },
                { val: "Poster / Print", label: "Poster / Print" },
                { val: "Sticker / Other", label: "Sticker / Other" },
            ],
            nameLabel: "Your Name",
            namePh: "Your name",
            emailLabel: "Your Email",
            emailPh: "you@example.com",
            noteLabel: "Optional Note (size, color, etc.)",
            notePh: "e.g. Black T-shirt, size L...",
            submit: "Send Request",
            sending: "Sending...",
            success: "Request sent! I'll email you a direct link to order the product as soon as it's ready.",
            error: "Unable to send right now. Please try again or email contact@ahmadqaddura.com.",
            close: "Close",
        };
    }

    function esc(s) {
        return String(s || "").replace(/[&<>"']/g, m => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
        }[m]));
    }

    function ensureModal() {
        if (modalEl) return modalEl;
        const c = getCopy();
        const wrap = document.createElement("div");
        wrap.className = "req-modal-backdrop";
        wrap.id = "req-merch-modal";
        wrap.setAttribute("role", "dialog");
        wrap.setAttribute("aria-modal", "true");
        wrap.setAttribute("aria-labelledby", "req-merch-title");
        wrap.innerHTML = `
            <div class="req-modal" data-no-i18n>
                <div class="req-modal-head">
                    <div>
                        <h3 id="req-merch-title">${esc(c.heading)}</h3>
                        <p class="req-modal-sub">${esc(c.sub)}</p>
                    </div>
                    <button type="button" class="req-modal-close" aria-label="${esc(c.close)}">&times;</button>
                </div>
                <div class="req-cartoon-badge" id="req-cartoon-badge"></div>
                <form id="req-merch-form">
                    <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;">
                    <div class="req-field">
                        <label>${esc(c.productLabel)}</label>
                        <div class="req-product-pills" id="req-product-pills">
                            ${c.products.map((p, i) => `<button type="button" class="req-pill${i === 0 ? " active" : ""}" data-prod="${esc(p.val)}">${esc(p.label)}</button>`).join("")}
                        </div>
                    </div>
                    <div class="req-field">
                        <label for="req-name">${esc(c.nameLabel)}</label>
                        <input type="text" id="req-name" required maxlength="120" placeholder="${esc(c.namePh)}">
                    </div>
                    <div class="req-field">
                        <label for="req-email">${esc(c.emailLabel)}</label>
                        <input type="email" id="req-email" dir="ltr" required maxlength="160" placeholder="${esc(c.emailPh)}">
                    </div>
                    <div class="req-field">
                        <label for="req-note">${esc(c.noteLabel)}</label>
                        <textarea id="req-note" rows="2" maxlength="1000" placeholder="${esc(c.notePh)}"></textarea>
                    </div>
                    <div class="req-status" id="req-status" aria-live="polite"></div>
                    <button type="submit" class="req-submit-btn" id="req-submit-btn">${esc(c.submit)}</button>
                </form>
            </div>
        `;
        document.body.appendChild(wrap);
        modalEl = wrap;

        wrap.querySelector(".req-modal-close").addEventListener("click", closeModal);
        wrap.addEventListener("click", (e) => {
            if (e.target === wrap) closeModal();
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && wrap.classList.contains("open")) closeModal();
        });

        const pillsWrap = wrap.querySelector("#req-product-pills");
        pillsWrap.addEventListener("click", (e) => {
            const btn = e.target.closest(".req-pill");
            if (!btn) return;
            pillsWrap.querySelectorAll(".req-pill").forEach(b => b.classList.toggle("active", b === btn));
        });

        const form = wrap.querySelector("#req-merch-form");
        const submitBtn = wrap.querySelector("#req-submit-btn");
        const statusEl = wrap.querySelector("#req-status");

        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const honey = form.querySelector('input[name="_honey"]');
            if (honey && honey.value) return;

            const activePill = pillsWrap.querySelector(".req-pill.active");
            const product = activePill ? activePill.getAttribute("data-prod") : "T-Shirt";
            const name = wrap.querySelector("#req-name").value.trim();
            const email = wrap.querySelector("#req-email").value.trim();
            const note = wrap.querySelector("#req-note").value.trim();

            submitBtn.disabled = true;
            submitBtn.textContent = c.sending;
            statusEl.className = "req-status";
            statusEl.textContent = "";

            const lines = [
                `PRINT / MERCH REQUEST`,
                `Cartoon: ${currentTitle}`,
                `Link: ${currentUrl}`,
                `Requested Product: ${product}`,
            ];
            if (note) lines.push(`Note: ${note}`);

            const controller = new AbortController();
            const timer = setTimeout(() => controller.abort(), 20000);
            try {
                const res = await fetch(CONTACT_API, {
                    method: "POST",
                    headers: { "Content-Type": "application/json", "Accept": "application/json" },
                    body: JSON.stringify({ name, email, message: lines.join("\n") }),
                    signal: controller.signal,
                });
                const data = await res.json().catch(() => ({}));
                if (res.ok && data.success) {
                    statusEl.className = "req-status success";
                    statusEl.textContent = c.success;
                    form.reset();
                } else {
                    statusEl.className = "req-status error";
                    statusEl.textContent = c.error;
                }
            } catch (_) {
                statusEl.className = "req-status error";
                statusEl.textContent = c.error;
            } finally {
                clearTimeout(timer);
                submitBtn.disabled = false;
                submitBtn.textContent = c.submit;
            }
        });

        return modalEl;
    }

    function openModal(title, url) {
        currentTitle = title || document.title;
        currentUrl = url || window.location.href;
        const m = ensureModal();
        m.querySelector("#req-cartoon-badge").textContent = currentTitle;
        const st = m.querySelector("#req-status");
        st.className = "req-status";
        st.textContent = "";
        m.classList.add("open");
        document.body.style.overflow = "hidden";
        const nameInput = m.querySelector("#req-name");
        if (nameInput) setTimeout(() => nameInput.focus(), 50);
    }

    function closeModal() {
        if (!modalEl) return;
        modalEl.classList.remove("open");
        document.body.style.overflow = "";
    }

    document.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-request-merch]");
        if (!btn) return;
        openModal(
            btn.getAttribute("data-cartoon-title") || "",
            btn.getAttribute("data-cartoon-url") || window.location.href
        );
    });
})();
