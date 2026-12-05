#!/usr/bin/env python3
"""Generate email drafts from a purpose and bullet points.

Project #48 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)
TONES = ("formal", "friendly", "concise")


def normalize_bullets(bullets) -> list[str]:
    if isinstance(bullets, str):
        lines = bullets.splitlines()
    elif isinstance(bullets, list):
        lines = [str(item) for item in bullets]
    else:
        lines = []
    cleaned = []
    for line in lines:
        text = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s*", "", line).strip()
        if text:
            cleaned.append(text)
    return cleaned


def lower_first(text: str) -> str:
    if not text:
        return text
    if text.startswith("I ") or text.startswith("I'"):
        return text
    return text[0].lower() + text[1:]


def make_subject(purpose: str) -> str:
    subject = purpose.strip().rstrip(".!?")
    if not subject:
        return "Quick message"
    subject = subject[0].upper() + subject[1:]
    if len(subject) > 78:
        subject = subject[:75].rstrip() + "..."
    return subject


def generate_email(
    recipient: str,
    purpose: str,
    tone: str = "formal",
    bullets=None,
    sender: str = "",
) -> dict:
    recipient = recipient.strip()
    purpose = purpose.strip().rstrip(".!?")
    bullets = normalize_bullets(bullets)
    if tone not in TONES:
        raise ValueError("tone must be one of: " + ", ".join(TONES))

    purpose_lower = lower_first(purpose)
    bullet_block = "\n".join("- " + item for item in bullets)
    signature = sender.strip()

    if tone == "formal":
        greeting = f"Dear {recipient},"
        opening = f"I am writing to {purpose_lower}."
        closing = "Please let me know if you need anything else."
        signoff = "Best regards,"
    elif tone == "friendly":
        greeting = f"Hi {recipient},"
        opening = f"Hope you are doing well! I wanted to reach out about {purpose_lower}."
        closing = "No rush at all - just let me know what you think."
        signoff = "Thanks so much,"
    else:
        greeting = f"Hi {recipient},"
        opening = f"{purpose[0].upper() + purpose[1:]}."
        closing = ""
        signoff = "Thanks,"

    parts = [greeting, "", opening]
    if bullet_block:
        parts.extend(["", bullet_block])
    if closing:
        parts.extend(["", closing])
    parts.extend(["", signoff])
    if signature:
        parts.append(signature)
    body = "\n".join(parts).strip()

    return {
        "subject": make_subject(purpose),
        "body": body,
        "tone": tone,
        "source": "offline",
    }


def llm_email(recipient: str, purpose: str, tone: str, bullets: list[str], sender: str) -> str | None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    bullet_text = "\n".join("- " + item for item in bullets) or "(none)"
    prompt = (
        f"Write a {tone} email to {recipient}.\n"
        f"Purpose: {purpose}\n"
        f"Points to include:\n{bullet_text}\n"
        f"Sign as: {sender or 'the sender'}\n"
        "Return only the email body, no subject line."
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You write clear, natural emails. Keep the requested tone."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.load(response)
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Email Writer</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 780px; margin: 40px auto; padding: 0 16px; color: #1e293b; }
  h1 { margin-bottom: 4px; }
  p.lead { color: #64748b; margin-top: 0; }
  label { display: block; font-weight: 600; margin: 16px 0 6px; }
  input, textarea, select { width: 100%; box-sizing: border-box; padding: 10px; border: 1px solid #cbd5e1; border-radius: 8px; font: inherit; }
  textarea { min-height: 120px; }
  .row { display: flex; gap: 12px; }
  .row > div { flex: 1; }
  button { margin-top: 18px; padding: 11px 20px; border: 0; border-radius: 8px; background: #2563eb; color: #fff; font-size: 1rem; cursor: pointer; }
  pre { background: #f1f5f9; padding: 16px; border-radius: 8px; white-space: pre-wrap; }
  .meta { color: #475569; font-size: .9rem; }
</style>
</head>
<body>
  <h1>Email Writer</h1>
  <p class="lead">Describe the purpose, add bullet points, pick a tone.</p>
  <form id="form">
    <div class="row">
      <div><label for="recipient">Recipient</label><input id="recipient" value="Jane" required></div>
      <div><label for="tone">Tone</label>
        <select id="tone">
          <option value="formal">Formal</option>
          <option value="friendly">Friendly</option>
          <option value="concise">Concise</option>
        </select>
      </div>
    </div>
    <label for="purpose">Purpose</label>
    <input id="purpose" value="request a project update" required>
    <label for="bullets">Bullet points (one per line)</label>
    <textarea id="bullets">Current status
Blockers
Next steps</textarea>
    <label for="sender">Your name</label>
    <input id="sender" value="Manzi">
    <button type="submit">Generate email</button>
  </form>
  <h2>Draft</h2>
  <p class="meta" id="meta"></p>
  <pre id="output">Your email will appear here.</pre>
<script>
document.getElementById("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    recipient: document.getElementById("recipient").value,
    purpose: document.getElementById("purpose").value,
    tone: document.getElementById("tone").value,
    bullets: document.getElementById("bullets").value,
    sender: document.getElementById("sender").value
  };
  const output = document.getElementById("output");
  output.textContent = "Writing...";
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (data.error) { output.textContent = data.error; return; }
    document.getElementById("meta").textContent = "Subject: " + data.subject + " (" + data.source + ")";
    output.textContent = data.body;
  } catch (error) {
    output.textContent = "Request failed.";
  }
});
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.post("/api/generate")
def api_generate():
    data = request.get_json(silent=True) or {}
    recipient = str(data.get("recipient", "")).strip()
    purpose = str(data.get("purpose", "")).strip()
    tone = str(data.get("tone", "formal")).strip().lower()
    if not recipient:
        return jsonify({"error": "recipient is required"}), 400
    if not purpose:
        return jsonify({"error": "purpose is required"}), 400
    if tone not in TONES:
        return jsonify({"error": "tone must be formal, friendly or concise"}), 400

    bullets = normalize_bullets(data.get("bullets", []))
    draft = generate_email(recipient, purpose, tone, bullets, str(data.get("sender", "")))
    if data.get("use_ai"):
        polished = llm_email(recipient, purpose, tone, bullets, str(data.get("sender", "")))
        if polished:
            draft["body"] = polished
            draft["source"] = "llm"
    return jsonify(draft)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)