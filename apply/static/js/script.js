// script.js - VoltTech E-commerce
document.addEventListener("DOMContentLoaded", function() {
    console.log("VoltTech: Script principal cargado correctamente.");

    // Validación opcional para los formularios de usuario
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            console.log("Enviando datos al servidor y base de datos...");
        });
    });
});