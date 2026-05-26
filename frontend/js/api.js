const API_BASE_URL = "http://127.0.0.1:5000/api";

function getToken() {
    return localStorage.getItem("bite_now_token");
}

function setSession(token, user) {
    localStorage.setItem("bite_now_token", token);
    localStorage.setItem("bite_now_user", JSON.stringify(user));
}

function getStoredUser() {
    try {
        return JSON.parse(localStorage.getItem("bite_now_user"));
    } catch {
        return null;
    }
}

function clearSession() {
    localStorage.removeItem("bite_now_token");
    localStorage.removeItem("bite_now_user");
}

function buildHeaders() {
    const headers = { "Content-Type": "application/json" };
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    return headers;
}

async function apiRequest(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers: {
            ...buildHeaders(),
            ...(options.headers || {})
        }
    });

    let data = null;
    try { data = await response.json(); } catch { data = {}; }

    if (response.status === 401 && (data.code === "TOKEN_EXPIRED" || data.code === "AUTH_REQUIRED" || data.code === "TOKEN_INVALID")) {
        const current = window.location.pathname.split("/").pop() || "index.html";
        clearSession();
        window.location.href = `../login.html?expired=${data.code === "TOKEN_EXPIRED"}&required=${data.code !== "TOKEN_EXPIRED"}&redirect=${encodeURIComponent(window.location.pathname)}`;
        throw new Error(data.error || "No autenticado");
    }

    if (!response.ok) {
        const error = new Error(data.error || "Error de solicitud");
        error.status = response.status;
        error.data = data;
        throw error;
    }

    return data;
}

function roleHome(role) {
    if (role === "restaurant") return "restaurant/dashboard.html";
    if (role === "admin") return "admin/dashboard.html";
    return "consumer/home.html";
}
