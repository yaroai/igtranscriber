"""Tiny web UI for the reel transcriber.

Run:
    python app.py
Then open http://localhost:5000.
"""

import hmac
import os
import tempfile
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, Response, render_template_string, request

load_dotenv(override=True)  # .env wins over any inherited shell env var

_pw = os.environ.get("APP_PASSWORD", "")
print(f"[startup] APP_PASSWORD set: {bool(_pw)}  (len={len(_pw)})")

from transcribe import download_audio, transcribe as transcribe_audio, format_with_timestamps

app = Flask(__name__)


def require_auth(view):
    """HTTP Basic Auth gate. If APP_PASSWORD is unset, auth is disabled (local dev)."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        expected = os.environ.get("APP_PASSWORD")
        if not expected:
            return view(*args, **kwargs)
        auth = request.authorization
        if not auth or not hmac.compare_digest(auth.password or "", expected):
            return Response(
                "Authentication required.",
                401,
                {"WWW-Authenticate": 'Basic realm="ig-transcriber"'},
            )
        return view(*args, **kwargs)
    return wrapped

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>IG Reel Transcriber</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: -apple-system, Segoe UI, system-ui, sans-serif;
         max-width: 720px; margin: 4rem auto; padding: 0 1rem; line-height: 1.5; }
  h1 { margin-bottom: 0.25rem; }
  p.lead { color: #666; margin-top: 0; }
  form { display: flex; gap: 0.5rem; margin: 1.5rem 0; }
  input[type=url] { flex: 1; padding: 0.6rem 0.8rem; font-size: 1rem;
                    border: 1px solid #ccc; border-radius: 6px; }
  button { padding: 0.6rem 1rem; font-size: 1rem; border: 0;
           background: #111; color: #fff; border-radius: 6px; cursor: pointer; }
  button:disabled { opacity: 0.6; cursor: progress; }
  .error { background: #fee; border: 1px solid #f99; color: #900;
           padding: 0.75rem 1rem; border-radius: 6px; }
  .transcript { background: #f6f6f6; padding: 1rem 1.25rem;
                border-radius: 6px; white-space: pre-wrap; word-wrap: break-word; }
  .row { display: flex; justify-content: space-between; align-items: center;
         margin-bottom: 0.5rem; }
  .copy { background: #eee; color: #111; font-size: 0.85rem; padding: 0.3rem 0.7rem; }
  @media (prefers-color-scheme: dark) {
    input[type=url] { background: #1a1a1a; color: #eee; border-color: #444; }
    .transcript { background: #1a1a1a; }
    .copy { background: #333; color: #eee; }
    p.lead { color: #aaa; }
  }
</style>
</head>
<body>
  <h1>IG Reel Transcriber</h1>
  <p class="lead">Paste a reel URL, get the transcript.</p>

  <form method="post" action="/transcribe" onsubmit="onSubmit()">
    <input type="url" name="url" placeholder="https://www.instagram.com/reel/..."
           value="{{ url or '' }}" required autofocus>
    <button id="go" type="submit">Transcribe</button>
  </form>

  {% if error %}
    <div class="error"><strong>Failed:</strong> {{ error }}</div>
  {% endif %}

  {% if transcript %}
    <div class="row">
      <strong>Transcript</strong>
      <button class="copy" type="button" onclick="copyTranscript()">Copy</button>
    </div>
    <div id="t" class="transcript">{{ transcript }}</div>
  {% endif %}

<script>
  function onSubmit() {
    const b = document.getElementById('go');
    b.disabled = true;
    b.textContent = 'Transcribing...';
  }
  function copyTranscript() {
    const t = document.getElementById('t');
    if (t) navigator.clipboard.writeText(t.textContent);
  }
</script>
</body>
</html>
"""


@app.get("/")
@require_auth
def index():
    return render_template_string(PAGE, transcript=None, error=None, url="")


@app.post("/transcribe")
@require_auth
def transcribe_route():
    url = (request.form.get("url") or "").strip()
    if not url:
        return render_template_string(PAGE, transcript=None, error="Please paste a URL.", url="")
    if not os.environ.get("OPENAI_API_KEY"):
        return render_template_string(
            PAGE, transcript=None, error="OPENAI_API_KEY is not set in the server's environment.", url=url
        )
    try:
        with tempfile.TemporaryDirectory() as tmp:
            audio = download_audio(url, Path(tmp))
            result = transcribe_audio(audio)
        text = format_with_timestamps(result)
        return render_template_string(PAGE, transcript=text, error=None, url=url)
    except Exception as e:
        return render_template_string(PAGE, transcript=None, error=str(e), url=url)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
