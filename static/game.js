(() => {
    const banner = document.createElement("div");
    banner.className = "cut-in";
    banner.setAttribute("aria-hidden", "true");
    banner.innerHTML = '<div><small></small><strong></strong><span></span></div>';
    document.body.appendChild(banner);
    const panel = document.querySelector(".editor-section, .deck .card");
    let timer;
    window.gameEffect = (state, detail = "") => {
        if (!panel) return;
        clearTimeout(timer);
        banner.classList.remove("active");
        panel.dataset.effect = state;
        if (state !== "correct") return;
        const compact = !!panel.closest(".deck");
        banner.classList.toggle("compact", compact);
        banner.querySelector("small").textContent = "PROGROW   /   " + (compact ? "INPUT" : "ALL TESTS PASSED");
        banner.querySelector("strong").textContent = compact ? "NICE!" : "ACCEPTED";
        banner.querySelector("span").textContent = detail;
        banner.classList.add("active");
        timer = setTimeout(() => banner.classList.remove("active"), compact ? 650 : 1450);
    };
})();
