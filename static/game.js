(() => {
    const music = document.getElementById("music");
    const toggle = document.getElementById("music-toggle");
    const label = document.getElementById("music-label");
    const slider = document.getElementById("music-volume");
    const read = key => {
        try { return localStorage.getItem("progrow." + key); } catch { return null; }
    };
    const write = (key, value) => {
        try { localStorage.setItem("progrow." + key, value); } catch { /* Private browsing */ }
    };
    let enabled = read("music") === "on";
    slider.value = read("volume") ?? "24";
    music.volume = slider.value / 100;
    const offset = Number(read("position"));
    if (offset > 0 && offset < 64) music.currentTime = offset;

    function show(playing, text) {
        toggle.setAttribute("aria-pressed", String(playing));
        label.textContent = text || (playing ? "BGM ON" : "BGM OFF");
    }
    async function resume() {
        if (!enabled || document.hidden || !music.paused) return;
        try {
            await music.play();
        } catch (error) {
            if (!enabled || error.name === "AbortError") return;
            show(false, error.name === "NotAllowedError" ? "▶ BGM" : "再試行");
        }
    }
    function suspend() {
        if (music.currentTime > 0) write("position", music.currentTime);
        music.pause();
    }
    music.onplaying = () => show(true);
    music.onpause = () => show(false);
    slider.oninput = () => {
        music.volume = slider.value / 100;
        write("volume", slider.value);
    };
    toggle.onclick = () => {
        enabled = music.paused;
        write("music", enabled ? "on" : "off");
        if (enabled) resume();
        else suspend();
    };
    document.addEventListener("visibilitychange", () => document.hidden ? suspend() : resume());
    window.addEventListener("pagehide", suspend);
    window.addEventListener("pageshow", resume);
    document.addEventListener("click", e => {
        if (!toggle.contains(e.target)) resume();
    });
    document.addEventListener("keydown", resume);
    resume();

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
