# Blink Communicator

A webcam-only communication aid for people who cannot speak or type. The user selects letters, words and phrases
with **eye blinks**, and a **local AI model** (free, private, no internet needed) predicts the next words and whole phrases
to make typing faster. English and Hindi (Devanagari) are supported.

> Status: hackathon prototype. Not a medical device. Tested on Windows + Chrome.

## How it works

```
Webcam -> MediaPipe Face Landmarker (in the browser) -> blink detection -> scanning keyboard -> text + speech
                                                                              |
                                          typed text -> predict_server.py (FastAPI) -> Ollama (local model)
                                                                              |
                                                        word + phrase suggestions come back to the page
```

- **Everything runs on your machine.** Video never leaves the browser. Typed text only goes to your own local server.
- **A quick blink moves the highlight +1; holding your eyes closed (about 0.4 s) selects.** A beep confirms the selection.
- If the AI server is off, the keyboard keeps working with a built-in word list ("Smart prediction offline").

## Quick start (Windows)

1. Install [Python 3.12 or 3.13](https://www.python.org/downloads/) and [Ollama](https://ollama.com).
2. Download the model once: `ollama pull qwen2.5:3b`
3. Install the Python packages: `pip install -r requirements.txt`
4. Double-click **`start.bat`**. It starts the prediction server and the page server, and opens the app in your browser.
5. Allow the camera, click **Calibrate blink**, and follow the prompts.

### Manual start (any OS)

Run these in two terminals, inside this folder:

```
uvicorn predict_server:app --port 8001
python -m http.server 8000
```

Then open **http://localhost:8000/index.html** in Chrome. It must be port 8000, because the prediction server only accepts requests from there.
(The camera only works on `localhost` or HTTPS, so do not open the file by double-clicking it.)

## Check that the AI part works

With the prediction server running: `python test_predict.py`. It checks Ollama and the server and prints sample suggestions with timings.

## Using the keyboard

| Control | What it does |
|---|---|
| Quick blink | Move the highlight to the next row / key |
| Hold eyes closed until the beep | Select the highlighted row / key |
| ↩ key (end of a row) | Go back to choosing a row |
| Hold eyes closed 5 s, then open | Erase the last letter (a tone sounds at 5 s) |
| Hold eyes closed 10 s | Sleep: the screen dims and input is ignored, but the camera stays on. Hold 10 s again to wake (a caregiver can also click the screen) |
| Speak | Reads the sentence aloud (browser voice) |
| Input mode | Alternative ways to move: wink, eyebrows, open mouth, or eye movement (look left / right / up / down) |
| Quick-blink minimum / Blink hold sliders | Tune so natural blinks do not move the highlight |
| Smart prediction | Turns the local AI suggestions on or off |
| Forget learned words | Clears the words the keyboard learned in this browser |
| Language (Voice language) | Switches keyboard, labels, prediction and voice between English and Hindi |

Space bar also works as a "select" key for testing without the camera.

## VS Code mode (experimental)

Lets the blink keyboard type into a real VS Code window, with GitHub Copilot's suggestions.

1. Install the bridge: run `vscode-bridge/install.bat`, then fully close and reopen VS Code. (Or open the `vscode-bridge` folder in VS Code and press **F5** to try it in a test window.)
2. In VS Code, install **GitHub Copilot** and sign in (a one-time step done with mouse and keyboard).
3. Put the browser window and VS Code **side by side** (Win + Left / Right). Do not let VS Code cover the browser: a hidden window pauses the camera.
4. Click once inside the VS Code editor so it has focus. In the page, set **Send keys to** to **VS Code**. You should see a "VS Code ✓" message.
5. The code keyboard has: Copilot actions (accept / next / previous / suggest / ask Copilot chat), language snippets, symbols, letters, and editor commands (save, run, undo, format).

The bridge only listens on `127.0.0.1` and only accepts requests from `http://localhost:8000`.

## Eye movement mode (no blinking needed)

Choose **Input mode > Eye movement**, then press **Calibrate eye movement** and follow the prompts (centre, right, left, up, down).
Glance **right** = next, **left** = previous, **down** = choose, **up** = back (or delete). Keep glancing sideways to keep moving.
Webcam gaze is coarse: use clear glances, even lighting, and a steady head. Adjust **Gesture sensitivity** if it fires too easily or not enough.

## Configuration

| Setting | How |
|---|---|
| Different local model | `OLLAMA_MODEL=gemma2:2b` before starting uvicorn (PowerShell: `$env:OLLAMA_MODEL="gemma2:2b"`) |
| Use the paid Claude API instead | `PROVIDER=claude`, `ANTHROPIC_API_KEY=...` and `pip install anthropic`. **Never commit keys.** |

## Repo layout

```
index.html          the whole front end (camera, blink detection, keyboard, prediction client)
predict_server.py   local prediction API (FastAPI + Ollama)
test_predict.py     checks the server and times sample inputs
start.bat           one-click launcher for Windows
vscode-bridge/      EXPERIMENTAL, untested: VS Code extension so the keyboard can type into the editor
```

## Known limitations

- Blink detection needs even lighting and a face turned to the camera; calibrate per person and per setup.
- Natural blinks can occasionally move the highlight. Raise "Quick-blink minimum" if this happens.
- A 3B local model gives modest suggestions, and Hindi quality is weaker than English. Try a bigger model if your GPU allows.
- The **VS Code mode** (Send keys to > VS Code) and `vscode-bridge/` are experimental and not yet verified end to end.
- Learned words are saved in the browser's local storage, not in this repo.

## Troubleshooting

- `ollama` not recognized: reinstall Ollama and open a **new** terminal.
- "Only one usage of each socket address": port 8001 or 8000 is already in use; close the old terminal.
- Panel says "Smart prediction offline": the prediction server or Ollama is not running.
- No camera: use `http://localhost:8000`, allow camera permission, and close other apps using the webcam.
