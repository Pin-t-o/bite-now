const form = document.getElementById("loginForm");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const generalMessage = document.getElementById("generalMessage");
const params = new URLSearchParams(window.location.search);

function setError(id, message) {
    document.getElementById(id).textContent = message || "";
}

function setMessage(text, type = "error") {
    generalMessage.textContent = text || "";
    generalMessage.className = text ? `message ${type}` : "hidden";
}

if (params.get("expired") === "true") {
    setMessage("La sesión expiró. Inicia sesión nuevamente.", "info");
} else if (params.get("required") === "true") {
    setMessage("Debes iniciar sesión para acceder.", "info");
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    setError("emailError", "");
    setError("passwordError", "");
    setMessage("");

    const email = emailInput.value.trim();
    const password = passwordInput.value.trim();
    let invalid = false;

    if (!email) { setError("emailError", "El correo es obligatorio"); invalid = true; }
    if (!password) { setError("passwordError", "La contraseña es obligatoria"); invalid = true; }
    if (invalid) return;

    try {
        const data = await apiRequest("/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password })
        });
        setSession(data.token, data.user);

        const redirect = params.get("redirect");
        if (redirect) {
            window.location.href = redirect;
            return;
        }
        window.location.href = roleHome(data.user.role);
    } catch (error) {
        setMessage(error.data?.error || "Credenciales incorrectas", "error");
    }
});
