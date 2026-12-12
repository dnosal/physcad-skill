# PhysCAD Plugin Development (`.physcadplugin`) Reference

Plugins are sandboxed, zero-build-tool JavaScript (and optional **WebAssembly**) packages. Enable in **Preferences -> Labs -> Third-party plugins**. Use plugins to turn repetitive multi-turn MCP sequences into one deterministic command or parametric timeline feature.

## 1. Package Layout & Sandbox Rules

- **Files:** `plugin.json`, `main.js`, optional `panel.html`, `panel.js`, `icon.svg`, optional `.wasm` module.
- **Capabilities:** Toolbar buttons, docked/floating panels, atomic Undo model edits, **custom Timeline features that preserve their settings**, CAM toolpaths, WebAssembly compute, and i18n translations.
- **Single-File Worker:** `main.js` runs in a sandboxed worker (`import` and `require` unsupported—bundle to a single file if using TypeScript).
- **Timeouts & kill rules:** Stopped if silent >15s or a command runs >60s; **5 errors in a minute** also stops it; **stopped 3 times → plugin is turned off**. Yield inside heavy loops with `await`.
- **No file paths:** PhysCAD refuses file-path arguments from plugins (*"plugins use files only through physcad.files"*). To open a file inside the running app: `physcad.files.read` → `document.new` + `document.load` (+ `document.rename`). `document.getJson` returns a wrapper `{json: ...}` — unwrap it before saving.
- **No Inline HTML Handlers:** `onclick="..."` in `panel.html` is blocked by sandbox; attach listeners in `panel.js`.
- **Packaging Gotcha:** Zip the *contents* of the plugin folder so `plugin.json` is at the zip root (never zip the parent directory), then rename `.zip` to `.physcadplugin`.

## 2. Live Dev Loop (Including MCP Self-Testing)

- Start or load an unzipped folder via **Preferences -> Plugins -> Developer: load from folder...** (auto-reloads on file save; errors appear under the plugin entry).
- **AI + MCP Loop (tools `plugins_list`, `plugins_devLoad`, `plugins_reload`, `plugins_run`):**
  - `plugins_devLoad {folder}` (absolute path of the folder holding `plugin.json`, desktop app only) runs it from the folder and answers with its state and errors. The first time, and whenever it asks for more permissions, **the person approves the permissions in PhysCAD's window** — tell them, don't retry.
  - `plugins_run {command:"plugin.<plugin id>.<name>", args}` runs a command to test it — only when the person has turned on *Offer its commands to the AI* (Preferences → Plugins). Everything it changes is one undo step; it works in the document in front.
  - The in-app guide for writing plugins is `docs/plugins-ai-guide.md` (named by `plugins_devLoad`'s description); follow it where it differs from this file.
  - From a plugin, `cam.post` writes G-code only to a folder the person approved for it (`physcad.files.pickFolder`, `files` permission).

## 3. Manifest Schema (`plugin.json`)

```json
{
  "id": "com.author.plugin-slug",
  "name": "Plugin Display Name",
  "version": "1.0.0",
  "author": "Author Name",
  "description": "Concise description of what the plugin does.",
  "apiVersion": 1,
  "main": "main.js",
  "icon": "icon.svg",
  "permissions": ["model.write", "ui"],
  "network": [],
  "ui": [
    {
      "id": "main-panel",
      "title": "Panel Title",
      "html": "panel.html",
      "place": "right"
    }
  ],
  "translations": {
    "pl": {
      "Make box": "Utwórz prostopadłościan"
    }
  }
}
```

- `id`: Strict lowercase reverse-domain (`com.yourname.tool`).
- `place`: `"right"` (docked) or `"floating"` (supports `width`/`height` in px).
- `permissions`: least privilege from `model.read`, `model.write`, `cam`, `view`, `files`, `ui`, `network` (network also needs https domains listed in `network`). Unknown manifest fields are refused at install. Unsigned plugins show an install warning.

## 4. Complete JavaScript API (`main.js`)

All length arguments are in **`mm`**, angles in **`deg`**, using the same command namespace as MCP:

| API Call | Purpose |
| :--- | :--- |
| `physcad.commands.register(def)` | Registers a custom command (JSON Schema `params`, `async run(args)`). |
| `physcad.commands.run(name, args)` | Runs any permitted PhysCAD command (`model.box`, `model.extrude`, `sketch.create`, `cam.*`, ...) or own command by short name. |
| `physcad.ui.addToolbarButton(opts)` | Adds toolbar button bound to a command. |
| `physcad.ui.openPanel(id)` / `closePanel(id)` / `toast(msg, level)` | Controls plugin panels and notifications. |
| `physcad.model.selection()` / `document()` | Reads active selection and document state. |
| `physcad.events.on(name, fn)` | Subscribes to `selectionChanged`, `documentOpened`, `documentSaved`, `toolChanged`, `unitsChanged`. |
| `physcad.storage.get` / `set` / `remove` / `keys` | Plugin-private persistent storage (**256 KB** limit). |
| `physcad.files.open` / `save` / `pickFolder` / `read` / `write` / `list` | File I/O scoped to user dialogs or approved folders. |
| `physcad.net.fetch(url, options)` | Network requests restricted to domains declared in `plugin.json` `network` (desktop app only). |
| `physcad.units()` / `physcad.tx(text, ...args)` | Reads document display units and resolves manifest translations. |

### Minimal Command Example

```javascript
physcad.commands.register({
  id: "createBracket",
  title: "Create Bracket",
  description: "Creates a parametric mounting bracket (mm).",
  params: {
    type: "object",
    properties: {
      width: { type: "number" },
      height: { type: "number" },
      thickness: { type: "number" }
    },
    additionalProperties: false
  },
  async run({ width = 50, height = 30, thickness = 4 }) {
    if (width <= 0 || height <= 0 || thickness <= 0) {
      throw new Error("All dimensions must be > 0 mm");
    }
    await physcad.commands.run("model.box", {
      origin: [0, 0, 0],
      size: [width, thickness, height]
    });
    await physcad.storage.set("lastWidth", width);
    await physcad.ui.toast(physcad.tx("Bracket created"), "success");
    return { width, height, thickness };
  }
});

physcad.ui.addToolbarButton({
  command: "createBracket",
  tip: physcad.tx("Create Bracket")
});
```
