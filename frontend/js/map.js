let map;
let markersLayer;
let lastValidMarkers = [];
let stale = false;
const DEFAULT_CENTER = [6.16667, -75.5667];
const staleBox = document.getElementById("staleBox");
const mapList = document.getElementById("mapList");

function showStale(show) {
    stale = show;
    staleBox.classList.toggle("hidden", !show);
}

function initMap() {
    try {
        map = L.map("map").setView(DEFAULT_CENTER, 14);
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: "&copy; OpenStreetMap"
        }).addTo(map);
        markersLayer = L.markerClusterGroup();
        map.addLayer(markersLayer);
    } catch {
        document.getElementById("mapError").classList.remove("hidden");
    }
}

function renderMarkers(markers) {
    markersLayer.clearLayers();
    mapList.innerHTML = "";

    if (!markers.length) {
        mapList.innerHTML = `<div class="map-item"><p class="muted">No existen promociones activas en esta área.</p></div>`;
        return;
    }

    const batch = [];
    markers.forEach(marker => {
        const leafletMarker = L.marker([marker.latitude, marker.longitude])
            .bindPopup(`<strong>${marker.restaurant_name}</strong><br>${marker.title}<br>${marker.stock} cupos`);
        batch.push(leafletMarker);

        const item = document.createElement("div");
        item.className = "map-item";
        item.innerHTML = `<h3>📍 ${marker.restaurant_name}</h3><p class="muted">${marker.title} · ${marker.stock} cupos</p>`;
        item.addEventListener("click", () => {
            map.setView([marker.latitude, marker.longitude], 16);
            leafletMarker.openPopup();
        });
        mapList.appendChild(item);
    });
    markersLayer.addLayers(batch);
}

async function loadMapMarkers({ silent = false } = {}) {
    try {
        const data = await apiRequest("/map/promotions");
        lastValidMarkers = data.markers;
        renderMarkers(data.markers);
        showStale(false);
    } catch {
        if (!silent) {
            document.getElementById("mapError").classList.remove("hidden");
        }
        if (lastValidMarkers.length) {
            renderMarkers(lastValidMarkers);
        }
        showStale(true);
    }
}

function locateUser() {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
        position => {
            const latlng = [position.coords.latitude, position.coords.longitude];
            L.circleMarker(latlng, { radius: 9 }).addTo(map).bindPopup("Tu ubicación");
            map.setView(latlng, 14);
        },
        () => {
            map.setView(DEFAULT_CENTER, 14);
        }
    );
}

window.addEventListener("online", () => loadMapMarkers({ silent: true }));
window.addEventListener("offline", () => showStale(true));

(async function init() {
    const user = await requireAuth(["consumer"]);
    if (!user) return;
    initMap();
    locateUser();
    await loadMapMarkers();
    setInterval(() => loadMapMarkers({ silent: true }), 30000);
})();
