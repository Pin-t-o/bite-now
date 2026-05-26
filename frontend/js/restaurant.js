async function loadRestaurantDashboard() {
    const user = await requireAuth(["restaurant"]);
    if (!user) return;
    const displayName = user.restaurant_profile?.restaurant_name || user.full_name;
    document.getElementById("restaurantName").textContent = displayName;
    const sidebarName = document.getElementById("sidebarRestaurantName");
    if (sidebarName) sidebarName.textContent = displayName;
    loadRestaurantPromotions();
    loadRestaurantReservations();
}

function statusLabel(status) {
    return `<span class="status ${status}">${status}</span>`;
}

async function loadRestaurantPromotions() {
    const body = document.getElementById("promotionsBody");
    if (!body) return;
    body.innerHTML = `<tr><td colspan="5">Cargando...</td></tr>`;
    try {
        const data = await apiRequest("/promotions/restaurant/mine");
        const promotions = data.promotions || [];
        const totalStock = promotions.reduce((sum, p) => sum + Number(p.stock || 0), 0);
        const activeCount = promotions.filter(p => p.status === "active").length;
        const statPromotions = document.getElementById("statPromotions");
        const statActive = document.getElementById("statActive");
        const statStock = document.getElementById("statStock");
        if (statPromotions) statPromotions.textContent = promotions.length;
        if (statActive) statActive.textContent = activeCount;
        if (statStock) statStock.textContent = totalStock;
        if (!promotions.length) {
            body.innerHTML = `<tr><td colspan="5">No hay promociones creadas.</td></tr>`;
            return;
        }
        body.innerHTML = promotions.map(p => `
            <tr>
                <td>${p.title}</td>
                <td>${p.stock}</td>
                <td>${statusLabel(p.status)}</td>
                <td>${new Date(p.valid_until).toLocaleDateString()}</td>
                <td><button class="btn btn-danger" onclick="deletePromotion(${p.id})">Eliminar</button></td>
            </tr>
        `).join("");
    } catch {
        body.innerHTML = `<tr><td colspan="5">No pudimos cargar promociones.</td></tr>`;
    }
}

async function deletePromotion(id) {
    if (!confirm("¿Eliminar esta promoción?")) return;
    try {
        await apiRequest(`/promotions/${id}`, { method: "DELETE" });
        loadRestaurantPromotions();
    } catch (error) {
        alert(error.data?.error || "No pudimos eliminar la promoción");
    }
}

async function loadRestaurantReservations() {
    const body = document.getElementById("reservationsBody");
    if (!body) return;
    body.innerHTML = `<tr><td colspan="4">Cargando...</td></tr>`;
    try {
        const data = await apiRequest("/promotions/restaurant/reservations");
        const reservations = data.reservations || [];
        const statReservations = document.getElementById("statReservations");
        if (statReservations) statReservations.textContent = reservations.length;
        if (!reservations.length) {
            body.innerHTML = `<tr><td colspan="4">No hay reservas todavía.</td></tr>`;
            return;
        }
        body.innerHTML = reservations.map(r => `
            <tr>
                <td>${r.promotion?.title || "Promo"}</td>
                <td>${r.coupon_code}</td>
                <td>${statusLabel(r.status)}</td>
                <td>${new Date(r.created_at).toLocaleString()}</td>
            </tr>
        `).join("");
    } catch {
        body.innerHTML = `<tr><td colspan="4">No pudimos cargar reservas.</td></tr>`;
    }
}

const promoForm = document.getElementById("promotionForm");
if (promoForm) {
    promoForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const msg = document.getElementById("generalMessage");
        msg.className = "hidden";
        const payload = {
            title: document.getElementById("title").value.trim(),
            description: document.getElementById("description").value.trim(),
            discount: document.getElementById("discount").value.trim(),
            original_price: document.getElementById("originalPrice").value,
            promo_price: document.getElementById("promoPrice").value,
            stock: document.getElementById("stock").value,
            valid_until: document.getElementById("validUntil").value,
            image_url: document.getElementById("imageUrl").value.trim()
        };
        try {
            await apiRequest("/promotions/", { method: "POST", body: JSON.stringify(payload) });
            msg.textContent = "Promoción creada correctamente";
            msg.className = "message success";
            promoForm.reset();
        } catch (error) {
            msg.textContent = error.data?.error || "No pudimos crear la promoción";
            msg.className = "message error";
        }
    });
}
