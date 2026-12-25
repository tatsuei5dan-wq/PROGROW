function createPythonEditor(input, container) {
    const base = "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs";
    const block = /^\s*(?:async\s+)?(?:if|elif|else|for|while|def|class|try|except|finally|with|match|case)\b.*:\s*(?:#.*)?$/;
    let editor;

    // Keep the native editor usable while loading or when the CDN is unavailable.
    input.addEventListener("keydown", event => {
        if (event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
        const start = input.selectionStart;
        const line = input.value.slice(0, start).split("\n").pop();
        const indent = line.match(/^ */)[0];
        if (event.key === "Enter") {
            event.preventDefault();
            input.setRangeText("\n" + indent + (block.test(line) ? "    " : ""),
                start, input.selectionEnd, "end");
        } else if (event.key === "Tab") {
            event.preventDefault();
            if (event.shiftKey) {
                const offset = start - line.length;
                input.setRangeText("", offset, offset + Math.min(4, indent.length), "preserve");
            } else {
                input.setRangeText(" ".repeat(4 - line.length % 4), start, input.selectionEnd, "end");
            }
        }
    });

    const loader = document.createElement("script");
    loader.src = base + "/loader.js";
    loader.onload = () => {
        window.require.config({paths: {vs: base}});
        window.require(["vs/editor/editor.main"], () => {
            window.require(["vs/basic-languages/python/python"], setup);
        });
    };
    function setup(python) {
        // Do not interrupt typing if loading was slow.
        if (input.disabled || document.activeElement === input || input.value !== input.defaultValue) return;
        monaco.languages.setLanguageConfiguration("python", {
            ...python.conf,
            onEnterRules: [
                {beforeText: block, action: {indentAction: monaco.languages.IndentAction.Indent}},
                ...(python.conf.onEnterRules || [])
            ]
        });
        container.hidden = false;
        editor = monaco.editor.create(container, {
            language: "python", value: input.value, theme: "vs-dark",
            ariaLabel: "Pythonコード", automaticLayout: true,
            autoIndent: "advanced", detectIndentation: false, tabSize: 4, insertSpaces: true,
            minimap: {enabled: false}, scrollBeyondLastLine: false,
            fontSize: 15, padding: {top: 12}, fixedOverflowWidgets: true
        });
        input.hidden = true;
    }
    document.head.appendChild(loader);

    return {
        defaultValue: input.defaultValue,
        focus() { (editor || input).focus(); },
        get value() { return editor ? editor.getValue() : input.value; },
        set value(text) {
            if (editor) editor.setValue(text);
            else input.value = text;
        },
        set disabled(value) {
            input.disabled = value;
            editor?.updateOptions({readOnly: value});
        }
    };
}
