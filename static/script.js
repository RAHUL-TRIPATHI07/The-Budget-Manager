// script.js

// Apply saved theme on page load
document.addEventListener("DOMContentLoaded", () => {
    const currentTheme = localStorage.getItem("theme") || "light";
    setTheme(currentTheme);

    const toggleBtn = document.getElementById("themeToggle");
    if (toggleBtn) {
        toggleBtn.addEventListener("click", () => {
            let newTheme = document.body.classList.contains("light-mode") ? "dark" : "light";
            setTheme(newTheme);
        });
    }
});

function setTheme(theme) {
    if (theme === "dark") {
        document.body.classList.remove("light-mode");
        document.body.classList.add("dark-mode");
        document.querySelectorAll(".card").forEach(el => el.classList.add("dark-mode"));
        document.querySelectorAll(".card").forEach(el => el.classList.remove("light-mode"));
        localStorage.setItem("theme", "dark");
    } else {
        document.body.classList.remove("dark-mode");
        document.body.classList.add("light-mode");
        document.querySelectorAll(".card").forEach(el => el.classList.add("light-mode"));
        document.querySelectorAll(".card").forEach(el => el.classList.remove("dark-mode"));
        localStorage.setItem("theme", "light");
    }
}
