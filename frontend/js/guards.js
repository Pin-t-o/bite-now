async function requireAuth(allowedRoles = []) {
    const token = getToken();
    const currentPath = window.location.pathname;

    if (!token) {
        window.location.href = `../login.html?required=true&redirect=${encodeURIComponent(currentPath)}`;
        return null;
    }

    try {
        const data = await apiRequest("/auth/me");
        const user = data.user;
        localStorage.setItem("bite_now_user", JSON.stringify(user));

        if (allowedRoles.length && !allowedRoles.includes(user.role)) {
            window.location.href = `../${roleHome(user.role)}`;
            return null;
        }
        return user;
    } catch {
        return null;
    }
}

function logout() {
    clearSession();
    window.location.href = "../login.html";
}
