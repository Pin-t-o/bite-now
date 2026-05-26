let currentPage = 1;
let hasMore = true;
let loading = false;
let reservationsByPromotion = new Map();
const grid = document.getElementById("promotionsGrid");
const stateBox = document.getElementById("stateBox");
const resultInfo = document.getElementById("resultInfo");
const searchInput = document.getElementById("searchInput");
const loadMoreBtn = document.getElementById("loadMoreBtn");

function money(value) {
    if (value === null || value === undefined) return "";
    return new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(value);
}

function showState(text, type = "info") {
    stateBox.className = text ? `message ${type}` : "hidden";
    stateBox.textContent = text || "";
}

function promotionCard(promo) {
    const reserved = reservationsByPromotion.get(promo.id);
    const card = document.createElement("article");
    card.className = "card promo-card";
    card.dataset.promotionId = promo.id;
    card.innerHTML = `
        <div class="promo-image">
            <span class="promo-badge">${promo.stock} cupos</span>
            ${promo.image_url ? `<img src="${promo.image_url}" alt="${promo.title}" style="width:100%;height:100%;object-fit:cover;">` : "▧"}
        </div>
        <div class="promo-body">
            <h3>${promo.restaurant_name}</h3>
            <p class="muted">${promo.title}</p>
            <p>${promo.description}</p>
            <div class="promo-meta">
                <span>📍 ${promo.address || "Medellín"}</span>
                <span>⏳ ${new Date(promo.valid_until).toLocaleDateString()}</span>
            </div>
            <div class="price-row">
                ${promo.original_price ? `<span class="old">${money(promo.original_price)}</span>` : ""}
                ${promo.promo_price ? `<span class="new">${money(promo.promo_price)}</span>` : `<span class="new">${promo.discount || "Promo"}</span>`}
            </div>
            <div class="promo-actions" id="action-${promo.id}">
                ${reserved ? `<div class="already">Already Reserved · ${reserved.coupon_code}</div>` : `<button class="btn btn-primary" onclick="reservePromotion(${promo.id})">Reservar promoción</button>`}
            </div>
        </div>
    `;
    return card;
}

async function loadReservations() {
    try {
        const data = await apiRequest("/promotions/my-reservations");
        reservationsByPromotion = new Map(data.reservations.map(r => [r.promotion_id, r]));
    } catch {
        reservationsByPromotion = new Map();
    }
}

async function loadPromotions({ reset = false } = {}) {
    if (loading || (!hasMore && !reset)) return;
    loading = true;
    showState("");
    loadMoreBtn.disabled = true;

    if (reset) {
        currentPage = 1;
        hasMore = true;
        grid.innerHTML = "";
    }

    try {
        await loadReservations();
        const q = encodeURIComponent(searchInput.value.trim());
        const data = await apiRequest(`/promotions/?page=${currentPage}&per_page=6&q=${q}`);
        resultInfo.textContent = `${data.total} promociones encontradas`;

        if (data.promotions.length === 0 && currentPage === 1) {
            grid.innerHTML = "";
            showState("No hay promociones disponibles", "info");
        } else {
            data.promotions.forEach(promo => grid.appendChild(promotionCard(promo)));
        }

        hasMore = data.has_more;
        loadMoreBtn.classList.toggle("hidden", !hasMore);
        currentPage += 1;
    } catch (error) {
        showState("No pudimos cargar las promociones. Reintentar", "error");
    } finally {
        loading = false;
        loadMoreBtn.disabled = false;
    }
}

async function reservePromotion(id) {
    const action = document.getElementById(`action-${id}`);
    try {
        action.innerHTML = `<button class="btn btn-primary" disabled>Reservando...</button>`;
        const data = await apiRequest(`/promotions/${id}/reserve`, { method: "POST" });
        reservationsByPromotion.set(id, data.reservation);
        action.innerHTML = `<div class="already">Already Reserved · ${data.reservation.coupon_code}</div>`;
        document.getElementById("couponText").textContent = data.reservation.coupon_code;
        document.getElementById("couponModal").classList.remove("hidden");
    } catch (error) {
        action.innerHTML = `<button class="btn btn-primary" onclick="reservePromotion(${id})">Reservar promoción</button>`;
        alert(error.data?.error || "No pudimos completar la reserva. Intenta nuevamente.");
        loadPromotions({ reset: true });
    }
}

function closeCouponModal() { document.getElementById("couponModal").classList.add("hidden"); }

function setupInfiniteScroll() {
    window.addEventListener("scroll", () => {
        if (window.innerHeight + window.scrollY >= document.body.offsetHeight - 260) {
            loadPromotions();
        }
    });
}

(async function init() {
    const user = await requireAuth(["consumer"]);
    if (!user) return;
    document.getElementById("profileName").textContent = user.full_name;
    loadMoreBtn.addEventListener("click", () => loadPromotions());
    searchInput.addEventListener("input", () => {
        clearTimeout(window.__searchTimer);
        window.__searchTimer = setTimeout(() => loadPromotions({ reset: true }), 350);
    });
    setupInfiniteScroll();
    loadPromotions({ reset: true });
})();
