
const codeArea = document.getElementById("code");
const timerElement = document.getElementById("timer");
const resultElement = document.getElementById("result");

const submitButton = document.getElementById("submit-button");
const resetButton = document.getElementById("reset-button");

const explanationButton =
    document.getElementById("explanation-button");

const explanation =
    document.getElementById("explanation");

const initialCode = codeArea.value;

let remaining = 15 * 60;
let finished = false;
let worker = null;
let executionTimeout = null;
let timerInterval = null;


// タイマー
function updateTimer() {
    const minutes = Math.floor(remaining / 60);
    const seconds = remaining % 60;

    timerElement.textContent =
        `${String(minutes).padStart(2, "0")}:` +
        `${String(seconds).padStart(2, "0")}`;

    if (remaining <= 60) {
        timerElement.classList.add("timer-warning");
    }
}

timerInterval = setInterval(() => {

    if (finished) return;

    remaining--;
    updateTimer();

    if (remaining <= 0) {
        finishChallenge("時間切れです。");
    }

}, 1000);


// 解説表示
function showExplanation() {
    explanation.hidden = false;
    explanation.scrollIntoView({
        behavior: "smooth"
    });
}

explanationButton.addEventListener("click", showExplanation);


// 終了処理
function finishChallenge(message) {
    if (finished) return;

    finished = true;

    clearInterval(timerInterval);
    clearTimeout(executionTimeout);

    if (worker) {
        worker.terminate();
        worker = null;
    }

    submitButton.disabled = true;
    codeArea.disabled = true;

    resultElement.textContent = message;

    explanationButton.hidden = false;
}


// コード提出
submitButton.addEventListener("click", () => {

    if (finished || worker) return;

    submitButton.disabled = true;

    resultElement.textContent = "Pythonを準備しています...";

    worker = new Worker("/static/pyodide-worker.js");

    const tests = [
        { input: "3 4", expected: "Even" },
        { input: "1 3", expected: "Odd" },
        { input: "2 2", expected: "Even" },
        { input: "100 101", expected: "Even" },
        { input: "5 7", expected: "Odd" }
    ];

    let started = false;

    worker.onmessage = (event) => {

        const data = event.data;

        if (data.type === "ready") {
            started = true;

            resultElement.textContent = "採点中...";

            executionTimeout = setTimeout(() => {
                if (worker) {
                    worker.terminate();
                    worker = null;
                }

                submitButton.disabled = false;
                resultElement.textContent =
                    "実行時間を超過しました。コードを確認してください。";
            }, 8000);

            worker.postMessage({
                code: codeArea.value,
                tests: tests
            });

            return;
        }

        if (data.type === "result") {

            clearTimeout(executionTimeout);

            const results = data.results;

            let correct = 0;
            let error = "";

            results.forEach((result, index) => {

                if (!result.success) {
                    error = result.error;
                    return;
                }

                if (
                    result.output.trim() ===
                    tests[index].expected
                ) {
                    correct++;
                }

            });

            worker.terminate();
            worker = null;

            if (error) {
                resultElement.textContent =
                    "実行エラー:\n" + error;

                submitButton.disabled = false;
                return;
            }

            if (correct === tests.length) {
                finishChallenge(
                    `AC! 全${tests.length}ケース正解しました！`
                );
            } else {
                resultElement.textContent =
                    `${correct} / ${tests.length} ケース正解\n` +
                    "もう一度コードを確認してみましょう。";

                submitButton.disabled = false;
            }

        }

        if (data.type === "error") {
            clearTimeout(executionTimeout);

            worker.terminate();
            worker = null;

            resultElement.textContent =
                "実行エラー: " + data.message;

            submitButton.disabled = false;
        }

    };

    worker.onerror = (event) => {
        clearTimeout(executionTimeout);

        worker.terminate();
        worker = null;

        resultElement.textContent =
            "実行環境でエラーが発生しました。";

        submitButton.disabled = false;
    };

    // Pyodideの初期化に時間がかかる場合も考慮
    executionTimeout = setTimeout(() => {

        if (!started && worker) {
            worker.terminate();
            worker = null;

            resultElement.textContent =
                "Pythonの読み込みに失敗しました。通信を確認してください。";

            submitButton.disabled = false;
        }

    }, 60000);

});


// コード初期化
resetButton.addEventListener("click", () => {

    if (finished || worker) return;

    codeArea.value = initialCode;

});
