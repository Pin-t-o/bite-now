const form = document.getElementById("registerForm");
const generalMessage = document.getElementById("generalMessage");

function fieldValue(id) { return document.getElementById(id).value.trim(); }
function setError(id, message) { document.getElementById(id).textContent = Array.isArray(message) ? message.join(". ") : (message || ""); }
function setMessage(text, type = "error") {
    generalMessage.textContent = text || "";
    generalMessage.className = text ? `message ${type}` : "hidden";
}
function validateEmail(email) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email); }
function passwordErrors(password) {
    const errors = [];
    if (password.length < 8) errors.push("La contraseña debe tener al menos 8 caracteres");
    if (!/[A-ZÁÉÍÓÚÑ]/.test(password)) errors.push("La contraseña debe incluir al menos una letra mayúscula");
    if (!/\d/.test(password)) errors.push("La contraseña debe incluir al menos un número");
    return errors;
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    ["fullNameError", "ageError", "emailError", "passwordError"].forEach(id => setError(id, ""));
    setMessage("");

    const payload = {
        full_name: fieldValue("fullName"),
        age: fieldValue("age"),
        email: fieldValue("email"),
        password: document.getElementById("password").value,
        role: "consumer"
    };

    let invalid = false;
    if (!payload.full_name) { setError("fullNameError", "El nombre es obligatorio"); invalid = true; }
    if (!payload.age) { setError("ageError", "La edad es obligatoria"); invalid = true; }
    else if (Number(payload.age) <= 15) { setError("ageError", "Debes tener al menos 15 años"); invalid = true; }
    if (!payload.email) { setError("emailError", "El correo es obligatorio"); invalid = true; }
    else if (!validateEmail(payload.email)) { setError("emailError", "Formato de correo inválido"); invalid = true; }
    if (!payload.password.trim()) { setError("passwordError", "La contraseña es obligatoria"); invalid = true; }
    else {
        const pErrors = passwordErrors(payload.password);
        if (pErrors.length) { setError("passwordError", pErrors); invalid = true; }
    }
    if (invalid) return;

    try {
        await apiRequest("/auth/register", {
            method: "POST",
            body: JSON.stringify(payload)
        });
        setMessage("Cuenta creada exitosamente. Ahora puedes iniciar sesión.", "success");
        setTimeout(() => window.location.href = "login.html", 900);
    } catch (error) {
        const fields = error.data?.fields || {};
        setError("fullNameError", fields.full_name);
        setError("ageError", fields.age);
        setError("emailError", fields.email);
        setError("passwordError", fields.password);
        setMessage(error.data?.error || "Ocurrió un error al crear la cuenta. Intenta nuevamente.", "error");
    }
});
