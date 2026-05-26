const forgotForm = document.getElementById("forgotForm");
const resetForm = document.getElementById("resetForm");
const generalMessage = document.getElementById("generalMessage");

function msg(text, type = "info") {
    generalMessage.textContent = text || "";
    generalMessage.className = text ? `message ${type}` : "hidden";
}
function setErr(id, text) { const el = document.getElementById(id); if (el) el.textContent = Array.isArray(text) ? text.join(". ") : (text || ""); }

if (forgotForm) {
    forgotForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        setErr("emailError", "");
        msg("");
        const email = document.getElementById("email").value.trim();
        if (!email) { setErr("emailError", "El correo es obligatorio"); return; }
        try {
            const data = await apiRequest("/password/forgot", {
                method: "POST",
                body: JSON.stringify({ email })
            });
            msg(data.message + (data.dev_reset_link ? ` | Demo: ${data.dev_reset_link}` : ""), "info");
        } catch (error) {
            msg(error.data?.error || "No pudimos procesar la solicitud. Intenta nuevamente.", "error");
        }
    });
}

if (resetForm) {
    const params = new URLSearchParams(window.location.search);
    document.getElementById("token").value = params.get("token") || "";
    resetForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        setErr("passwordError", "");
        msg("");
        const token = document.getElementById("token").value.trim();
        const password = document.getElementById("password").value;
        if (!token) { msg("El enlace no es válido. Solicita uno nuevo.", "error"); return; }
        try {
            const data = await apiRequest("/password/reset", {
                method: "POST",
                body: JSON.stringify({ token, password })
            });
            msg(data.message, "success");
            setTimeout(() => window.location.href = "login.html", 1000);
        } catch (error) {
            setErr("passwordError", error.data?.fields?.password);
            msg(error.data?.error || "No pudimos actualizar la contraseña. Intenta nuevamente.", "error");
        }
    });
}
