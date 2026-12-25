const byId = id => document.getElementById(id);
const {csrf, mode, problem, tests, attempt, limit} = JSON.parse(byId("config").textContent);
const code = createPythonEditor(byId("code"), byId("python-editor"));
const submit = byId("submit-button");
const result = byId("result");
const statusLine = byId("status");
const save = byId("save");
const deadline = Date.now() + limit * 1000;
let record = null;
let worker = null;
let timeout;

function remaining() {
    return Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
}

function tick() {
    const left = remaining();
    byId("timer").textContent = [Math.floor(left / 60), left % 60]
        .map(n => String(n).padStart(2, "0")).join(":");
    byId("timer").classList.toggle("timer-warning", left <= 60);
    if (!left) finish("timeout");
}

const interval = setInterval(tick, 250);
tick();

function stopWorker() {
    clearTimeout(timeout);
    worker?.terminate();
    worker = null;
    submit.disabled = false;
    code.disabled = false;
    byId("reset-button").disabled = false;
}

function finish(outcome) {
    if (record) return;
    const left = remaining();
    if (!left) outcome = "timeout";
    record = {mode, problem, attempt, outcome, solve_time: limit - left};
    clearInterval(interval);
    stopWorker();
    for (const element of [submit, code, byId("reset-button"), byId("end")]) {
        element.disabled = true;
    }
    const message = {
        correct: `正解！ 全${tests.length}ケース通過`,
        timeout: "時間切れ（不正解）",
        stop: "途中終了（不正解）"
    };
    result.textContent = message[outcome] + " · " + record.solve_time + "秒";
    window.gameEffect?.(outcome, "全" + tests.length + "ケース正解　/　" + record.solve_time + "秒");
    byId("explanation").hidden = false;
    result.scrollIntoView({behavior: outcome === "correct" || matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
    saveResult();
}

byId("end").onclick = () => finish("stop");
byId("reset-button").onclick = () => { code.value = code.defaultValue; };

submit.onclick = () => {
    if (record || worker) return;
    if (!remaining()) return finish("timeout");
    const current = new Worker("/static/pyodide-worker.js");
    worker = current;
    window.gameEffect?.("checking");
    submit.disabled = code.disabled = byId("reset-button").disabled = true;
    result.textContent = "Pythonを準備しています…";

    function retry(message) {
        if (worker !== current) return;
        stopWorker();
        window.gameEffect?.("retry");
        result.textContent = message;
    }

    timeout = setTimeout(() => retry("Pythonの読み込みに失敗しました。"), 60000);
    current.onerror = () => retry("実行環境を読み込めません。通信を確認してください。");
    current.onmessage = ({data}) => {
        if (worker !== current) return;
        if (!remaining()) return finish("timeout");
        clearTimeout(timeout);
        if (data.type === "ready") {
            result.textContent = "採点中…";
            timeout = setTimeout(() => retry("実行時間を超過しました。"), 8000);
            current.postMessage({code: code.value, tests});
        } else if (data.type === "result") {
            const error = data.results.find(r => !r.success);
            if (error) return retry("実行エラー\n" + error.error);
            const count = tests.filter((test, i) =>
                data.results[i].output.trim() === test.expected).length;
            if (count === tests.length) finish("correct");
            else retry(`${count} / ${tests.length} ケース正解。時間内は再提出できます。`);
        } else {
            retry("実行エラー " + data.message);
        }
    };
};

const fields = [byId("algorithm"), byId("weakness")];
for (const field of fields) {
    field.oninput = () => { statusLine.textContent = "振り返りは未保存です。"; };
}

async function saveResult() {
    save.disabled = true;
    statusLine.textContent = "保存中…";
    const [algorithm, weakness] = fields.map(field => field.value);
    try {
        const response = await fetch("/save_result", {
            method: "POST",
            headers: {"X-CSRF-Token": csrf, "Content-Type": "application/json"},
            body: JSON.stringify({...record, algorithm, weakness}),
            keepalive: true
        });
        if ([401, 403, 409].includes(response.status)) {
            statusLine.textContent = "アカウントまたはセッションが変わったため保存できません。";
            return;
        }
        if (!response.ok) throw new Error();
        statusLine.textContent = fields[0].value !== algorithm || fields[1].value !== weakness
            ? "結果を保存しました。振り返りに未保存の変更があります。"
            : "学習記録を保存しました。";
    } catch {
        statusLine.textContent = "保存できませんでした。下の保存ボタンで再試行してください。";
    } finally {
        save.disabled = false;
    }
}
save.onclick = saveResult;
