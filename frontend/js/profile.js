(async function init() {
    const user = await requireAuth(["consumer", "restaurant", "admin"]);
    if (!user) return;
    document.getElementById("profileData").innerHTML = `
        <p><strong>Nombre:</strong> ${user.full_name}</p>
        <p><strong>Email:</strong> ${user.email}</p>
        <p><strong>Rol:</strong> ${user.role}</p>
        ${user.age ? `<p><strong>Edad:</strong> ${user.age}</p>` : ""}
    `;
})();
