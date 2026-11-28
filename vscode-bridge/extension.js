const vscode = require("vscode");
const http = require("http");
const PORT = 17777;

// Named editor actions the blink keyboard can trigger.
const CMD = {
  accept: "editor.action.inlineSuggest.commit",   suggest: "editor.action.inlineSuggest.trigger",
  nextSuggestion: "editor.action.inlineSuggest.showNext", prevSuggestion: "editor.action.inlineSuggest.showPrevious",
  dismiss: "editor.action.inlineSuggest.hide",
  left: "cursorLeft", right: "cursorRight", up: "cursorUp", down: "cursorDown",
  backspace: "deleteLeft", tab: "tab", undo: "undo", redo: "redo",
  save: "workbench.action.files.save", run: "workbench.action.debug.run",
  format: "editor.action.formatDocument", newFile: "workbench.action.files.newUntitledFile", focusEditor: "workbench.action.focusActiveEditorGroup", comment: "editor.action.commentLine", nextError: "editor.action.marker.next",
};

async function handle(m) {
  const run = (c, a) => vscode.commands.executeCommand(c, a);
  switch (m.type) {
    case "type": {
      const text = String(m.text);
      if (vscode.window.state.focused) return run("type", { text });                 // behaves like real typing, so Copilot/IntelliSense react
      const ed = vscode.window.activeTextEditor;                                     // VS Code not focused: insert directly instead
      if (!ed) throw new Error("no active editor");
      await ed.edit((b) => ed.selections.forEach((sel) => b.replace(sel, text)));
      return run("editor.action.inlineSuggest.trigger");
    }
    case "cmd":     if (CMD[m.name]) return run(CMD[m.name]); throw new Error("unknown command");
    case "snippet": return run("editor.action.insertSnippet", { snippet: String(m.snippet) });
    case "chat":    return run("workbench.action.chat.open", { query: String(m.text) });   // Copilot Chat
    case "inline":  return run("inlineChat.start", { message: String(m.text), autoSend: true }); // Copilot edit in the file
    default: throw new Error("unknown type");
  }
}

exports.activate = (ctx) => {
  try {
  const allowed = vscode.workspace.getConfiguration("blinkBridge").get("allowedOrigins");
  const srv = http.createServer((req, res) => {
    const origin = req.headers.origin;
    if (!allowed.includes(origin)) { res.writeHead(403); return res.end(); }   // only the blink page may send commands
    res.setHeader("Access-Control-Allow-Origin", origin);
    res.setHeader("Access-Control-Allow-Headers", "content-type");
    res.setHeader("Access-Control-Allow-Methods", "GET,POST,OPTIONS");
    if (req.method === "OPTIONS") { res.writeHead(204); return res.end(); }
    if (req.method === "GET") { res.writeHead(200); return res.end("ok"); }
    let body = "";
    req.on("data", (d) => (body += d));
    req.on("end", async () => {
      try { await handle(JSON.parse(body)); res.writeHead(200); res.end("ok"); }
      catch (e) { res.writeHead(500); res.end(String(e.message || e)); }
    });
  });
  srv.on("error", (e) => vscode.window.showWarningMessage("Blink bridge could not start (is another VS Code window already running it?): " + e.message));
  srv.listen(PORT, "127.0.0.1");                                              // localhost only
  const bar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left);
  bar.text = "$(eye) Blink bridge on"; bar.show();
  ctx.subscriptions.push(bar, { dispose: () => srv.close() });
  srv.on("listening", () => vscode.window.showInformationMessage("Blink bridge is listening on 127.0.0.1:" + PORT));
  } catch (e) { vscode.window.showErrorMessage("Blink bridge failed to start: " + (e && e.message || e)); }
};
exports.deactivate = () => {};