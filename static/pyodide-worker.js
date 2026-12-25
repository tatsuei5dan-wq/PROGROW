
importScripts(
    "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js"
);

let pyodide;

async function initialize() {
    pyodide = await loadPyodide();
    postMessage({ type: "ready" });
}

const ready = initialize();

onmessage = async (event) => {
    await ready;

    const { code, tests } = event.data;
    const results = [];

    try {
        for (const test of tests) {

            pyodide.globals.set("user_code", code);
            pyodide.globals.set("input_text", test.input);

            const result = await pyodide.runPythonAsync(`
import sys
import io
import contextlib
import traceback
import json

original_input = sys.stdin
output = io.StringIO()

try:
    sys.stdin = io.TextIOWrapper(io.BytesIO((input_text + chr(10)).encode()), encoding="utf-8")
    with contextlib.redirect_stdout(output):
        try:
            exec(compile(user_code, "<submission>", "exec"),
                 {"__name__": "__main__"})
        except SystemExit as exc:
            if exc.code not in (None, 0):
                raise

    answer = {
        "success": True,
        "output": output.getvalue(),
        "error": ""
    }

except BaseException:
    answer = {
        "success": False,
        "output": output.getvalue(),
        "error": traceback.format_exc()
    }

finally:
    sys.stdin = original_input

json.dumps(answer)
`);

            results.push(JSON.parse(result));

        }

        postMessage({
            type: "result",
            results: results
        });

    } catch (error) {
        postMessage({
            type: "error",
            message: String(error)
        });
    }
};
