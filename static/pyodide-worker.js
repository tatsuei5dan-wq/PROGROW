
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
import builtins
import io
import contextlib
import traceback
import json

original_input = builtins.input
output = io.StringIO()

try:
    lines = iter(input_text.splitlines())

    def custom_input(prompt=""):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError("入力が足りません")

    builtins.input = custom_input

    with contextlib.redirect_stdout(output):
        exec(compile(user_code, "<submission>", "exec"),
             {"__name__": "__main__"})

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
    builtins.input = original_input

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
