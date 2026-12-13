import json

import streamlit as st

_HTML = """
<div style="font-family:sans-serif;display:flex;gap:8px;flex-wrap:wrap">
  <button id="play">▶ Play</button>
  <button id="pause">⏸ Pause</button>
  <button id="stop">⏹ Stop</button>
  <button id="replay">↺ Replay</button>
</div>
<style>button{padding:10px 16px;border:1px solid #1F3A5F;border-radius:8px;
background:#fff;color:#1F3A5F;font-size:15px;cursor:pointer}
button:hover{background:#1F3A5F;color:#fff}</style>
<script>
const text = __TEXT__;
const synth = window.speechSynthesis;
const chunks = text.match(/[^.!?\\n]+[.!?]*\\s*/g) || [text];
let i = 0, token = 0, state = "idle";

function next(t) {
  if (t !== token || i >= chunks.length) { if (t === token) state = "idle"; return; }
  const u = new SpeechSynthesisUtterance(chunks[i]);
  u.lang = "en-US"; u.rate = 0.9;
  u.onend = () => { if (t === token && state === "playing") { i++; next(t); } };
  synth.speak(u);
}
function start() { synth.cancel(); token++; i = 0; state = "playing"; next(token); }

document.getElementById("play").onclick = () => {
  if (state === "paused") { synth.resume(); state = "playing"; } else start();
};
document.getElementById("pause").onclick = () => {
  if (state === "playing") { synth.pause(); state = "paused"; }
};
document.getElementById("stop").onclick = () => { token++; state = "idle"; synth.cancel(); };
document.getElementById("replay").onclick = start;
window.addEventListener("pagehide", () => synth.cancel());
</script>
"""


def speech_player(text: str):
    """Browser text-to-speech (Web Speech API): play / pause / stop / replay."""
    payload = json.dumps(text).replace("</", "<\\/")
    page = _HTML.replace("__TEXT__", payload).strip()
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(page, height=60)
    else:  # older Streamlit
        import streamlit.components.v1 as components
        components.html(page, height=60)