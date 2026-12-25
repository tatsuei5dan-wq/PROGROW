const el = id => document.getElementById(id);
const {deck, csrf} = JSON.parse(el("cards").textContent);
const editor = createPythonEditor(el("code"), el("python-editor"));
let index = 0, solved = 0, started, record;
let worker, ready = false, busy = false, timer;

function renderCard() {
    window.gameEffect?.("idle");
    const card = deck[index];
    el("progress").value = index;
    el("count").textContent = Math.min(index + 1, deck.length) + " / " + deck.length;
    if (!card) {
        worker?.terminate();
        el("exercise").hidden = true;
        el("title").textContent = "一周完了！";
        el("task").textContent = solved + "枚正解 · 解答を確認したカード " + (deck.length - solved) + "枚";
        el("again").hidden = false;
        el("again").focus();
        return;
    }
    record = null;
    el("title").textContent = card.title;
    el("task").textContent = card.description;
    el("sample").textContent = card.tests[0].input;
    el("expected").textContent = card.tests[0].expected;
    el("solution").hidden = el("next").hidden = el("retry").hidden = true;
    el("show").hidden = el("run").hidden = false;
    el("feedback").textContent = "Ctrl / ⌘ + Enter でチェック";
    el("saved").textContent = "";
    editor.disabled = false;
    editor.value = "";
    if (index) editor.focus();
    started = Date.now();
}

function release(message, reset = false) {
    clearTimeout(timer);
    if (reset) {
        worker?.terminate();
        worker = null;
        ready = false;
    }
    busy = false;
    window.gameEffect?.("retry");
    el("run").disabled = el("show").disabled = editor.disabled = false;
    el("feedback").textContent = message;
}

function execute() {
    el("feedback").textContent = "チェック中…";
    clearTimeout(timer);
    timer = setTimeout(() => release("実行が長すぎます。コードを確認してください。", true), 8000);
    worker.postMessage({code: editor.value, tests: deck[index].tests});
}

// 同じページでPython環境を再利用し、カードごとの読み込みを省く。
function prepare() {
    const current = worker = new Worker("/static/pyodide-worker.js");
    current.onerror = () => {
        if (worker === current) release("Pythonを読み込めません。通信を確認してください。", true);
    };
    current.onmessage = ({data}) => {
        if (worker !== current) return;
        if (data.type === "ready") {
            ready = true;
            if (busy) execute();
            return;
        }
        if (!busy) return;
        if (data.type !== "result") return release(data.message, true);
        const tests = deck[index].tests;
        const i = data.results.findIndex((r, i) =>
            !r.success || r.output.replace(/\r?\n$/, "") !== tests[i].expected);
        if (i === -1) {
            release("正解！ Enter で次へ");
            finish(true);
        } else {
            const r = data.results[i];
            release(r.success ? "この入力でも試してみよう\n" + tests[i].input +
                "\nあなたの出力\n" + (r.output || "（空）") : r.error);
            editor.focus();
        }
    };
}

function check() {
    if (busy || record || !deck[index]) return;
    if (!editor.value.trim()) return release("コードを書いてからチェックしてください。");
    busy = true;
    window.gameEffect?.("checking");
    el("run").disabled = el("show").disabled = editor.disabled = true;
    if (!worker) prepare();
    if (ready) execute();
    else {
        el("feedback").textContent = "Pythonを準備中…";
        timer = setTimeout(() => release("読み込めません。再度お試しください。", true), 60000);
    }
}

function finish(correct) {
    if (busy || record) return;
    window.gameEffect?.(correct ? "correct" : "idle", (index + 1) + " / " + deck.length);
    if (correct) solved++;
    else {
        el("solution").textContent = deck[index].solution;
        el("solution").hidden = false;
        el("feedback").textContent = "解答例 · Enter で次へ";
    }
    record = {mode: "input", problem: deck[index].key, outcome: correct ? "correct" : "stop",
        solve_time: Math.max(0, Math.floor((Date.now() - started) / 1000)),
        attempt: crypto.randomUUID().replaceAll("-", "")};
    editor.disabled = el("run").hidden = el("show").hidden = true;
    el("progress").value = index + 1;
    el("next").hidden = false;
    el("next").textContent = index + 1 === deck.length ? "結果を見る →" : "次へ →";
    save();
}

async function save() {
    el("next").disabled = el("retry").hidden = true;
    el("saved").textContent = "保存中…";
    try {
        const res = await fetch("/save_result", {method: "POST",
            headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
            body: JSON.stringify(record), signal: AbortSignal.timeout(5000)});
        if (!res.ok || (await res.json()).status !== "success") throw new Error();
        el("saved").textContent = "";
    } catch {
        el("saved").textContent = "未保存です。次に進むとこの記録は残りません。";
        el("retry").hidden = false;
    }
    el("next").disabled = false;
    el("next").focus();
}

el("run").onclick = check;
el("show").onclick = () => finish(false);
el("retry").onclick = save;
el("next").onclick = () => { index++; renderCard(); };
document.addEventListener("keydown", event => {
    if (event.isComposing || event.key !== "Enter" || event.repeat) return;
    if ((event.metaKey || event.ctrlKey) && !record) {
        event.preventDefault();
        event.stopPropagation();
        check();
    }
}, true);
renderCard();
prepare();
