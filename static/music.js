(() => {
    const track = document.getElementById("music-track");
    const toggle = document.getElementById("music-toggle");
    const label = document.getElementById("music-label");
    const slider = document.getElementById("music-volume");
    function read(key) {
        try { return localStorage.getItem("progrow." + key); } catch { return null; }
    }
    function write(key, value) {
        try { localStorage.setItem("progrow." + key, value); } catch { /* Storage unavailable */ }
    }

    const preference = "track." + track.dataset.scene;
    const saved = read(preference);
    if ([...track.options].some(option => option.value === saved)) track.value = saved;
    slider.value = read("volume") ?? "24";
    let enabled = read("music") === "on";
    let context, master, playing, pending, leaving = false;

    function show(text) {
        toggle.setAttribute("aria-pressed", String(!!playing));
        label.textContent = text || (playing ? "BGM ON" : "BGM OFF");
    }

    function remember() {
        if (!playing) return;
        const elapsed = context.currentTime - playing.started;
        write("position." + playing.key, elapsed % playing.node.buffer.duration);
    }

    function stop(fade = 0) {
        pending?.abort();
        pending = null;
        if (!playing) return;
        remember();
        const {node, gain} = playing;
        const now = context.currentTime;
        gain.gain.cancelScheduledValues(now);
        gain.gain.setValueAtTime(gain.gain.value, now);
        gain.gain.linearRampToValueAtTime(0, now + fade);
        node.stop(now + fade);
        playing = null;
        show();
    }

    async function start() {
        if (!enabled || document.hidden || leaving || pending || playing?.key === track.value) return;
        context ??= new AudioContext();
        if (!master) {
            master = context.createGain();
            master.gain.value = slider.value / 100;
            master.connect(context.destination);
        }
        if (context.state !== "running") {
            show("▶ BGM");
            // Autoplay can require a user gesture after full-page navigation.
            context.resume().then(() => {
                if (context.state === "running") start();
            }).catch(() => show("▶ BGM"));
            return;
        }
        const request = pending = new AbortController();
        const key = track.value;
        try {
            const response = await fetch(track.selectedOptions[0].dataset.url, {signal: request.signal});
            if (!response.ok) throw new Error();
            const buffer = await context.decodeAudioData(await response.arrayBuffer());
            if (pending !== request) return;
            pending = null;
            const fade = playing ? 0.65 : 0.18;
            stop(fade);
            const node = context.createBufferSource();
            const gain = context.createGain();
            node.buffer = buffer;
            node.loop = true;
            node.connect(gain).connect(master);
            const now = context.currentTime;
            const offset = Math.max(0, Number(read("position." + key)) || 0) % buffer.duration;
            gain.gain.setValueAtTime(0, now);
            gain.gain.linearRampToValueAtTime(1, now + fade);
            node.start(now, offset);
            playing = {key, node, gain, started: now - offset};
            show();
        } catch {
            if (pending !== request) return;
            pending = null;
            stop(0.1);
            show("再試行");
        }
    }

    toggle.onclick = () => {
        enabled = !playing && !pending;
        write("music", enabled ? "on" : "off");
        if (enabled) start();
        else stop(0.08);
    };
    slider.oninput = () => {
        master?.gain.setTargetAtTime(slider.value / 100, context.currentTime, 0.02);
        write("volume", slider.value);
    };
    track.onchange = () => {
        write(preference, track.value);
        pending?.abort();
        pending = null;
        start();
    };

    // Fade on internal route changes, leaving anchors and modified clicks alone.
    function navigate(event, url) {
        if (!playing || event.defaultPrevented || url.origin !== location.origin ||
            (url.pathname === location.pathname && url.search === location.search)) return;
        event.preventDefault();
        if (leaving) return;
        leaving = true;
        stop(0.12);
        setTimeout(() => location.assign(url.href), 130);
    }
    document.addEventListener("click", event => {
        if (toggle.contains(event.target)) return;
        start();
        const link = event.target.closest("a[href]");
        if (!link || link.target || event.button || event.ctrlKey || event.metaKey ||
            event.shiftKey || event.altKey || link.hasAttribute("download")) return;
        navigate(event, new URL(link.href));
    });
    document.querySelector("#today form")?.addEventListener("submit", event => {
        const url = new URL(event.target.action);
        url.search = new URLSearchParams(new FormData(event.target));
        navigate(event, url);
    });
    document.addEventListener("keydown", event => {
        if (!toggle.contains(event.target)) start();
    });
    document.addEventListener("visibilitychange", () => document.hidden ? stop() : start());
    window.addEventListener("pagehide", () => stop());
    window.addEventListener("pageshow", () => { leaving = false; start(); });
})();
