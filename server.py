from flask import Flask, request, jsonify, send_file, render_template_string
import joblib
import pandas as pd
import csv
import os
from datetime import datetime, timezone

app = Flask(__name__)

# -------------------------
# Base paths & config
# -------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Try several likely ZIP filenames (so you don't get the 'zip.zip' problem)
possible_names = [
    "phishing_extension.zip",
    "phishing_extension.zip.zip",
    "phishing_extension",
    "phishing_extension.zipx"
]
EXT_ZIP_PATH = None
for name in possible_names:
    p = os.path.join(BASE_DIR, name)
    if os.path.exists(p):
        EXT_ZIP_PATH = p
        break
if EXT_ZIP_PATH is None:
    EXT_ZIP_PATH = os.path.join(BASE_DIR, "phishing_extension.zip")
print("EXT_ZIP_PATH resolved to:", EXT_ZIP_PATH)

REPORT_FILE = os.path.join(BASE_DIR, "reports.csv")
MODEL_FILE = os.path.join(BASE_DIR, "phishing_model.pkl")

# -------------------------
# Load model with fallback
# -------------------------
model = None
expected_features = ["URL_Length", "has_phishy_keyword"]

try:
    model = joblib.load(MODEL_FILE)
    try:
        expected_features = list(model.feature_names_in_)
    except Exception:
        pass
    print("Loaded phishing_model.pkl, features:", expected_features)
except Exception as e:
    print("Warning: phishing_model.pkl not loaded (", e, "). Using demo fallback predictor.")
    # simple fallback model
    class FallbackModel:
        def predict(self, X):
            out = []
            for _, row in X.iterrows():
                s = " ".join([str(v).lower() for v in row.values])
                if "phishy" in s or "test-phishy" in s or "fakebank" in s or "bank-example" in s:
                    out.append(1)
                else:
                    out.append(0)
            return out
    model = FallbackModel()
    expected_features = ["URL_Length", "keyword_flag"]

# -------------------------
# Feature extractor
# -------------------------
def extract_features(url: str):
    feature_values = []
    for feature in expected_features:
        if "length" in feature.lower() or feature.lower().startswith("url"):
            feature_values.append(len(url))
        else:
            # produce numeric 0/1 when using real model, or a token for fallback
            if model.__class__.__name__ == "FallbackModel":
                feature_values.append("phishy" if ("phishy" in url.lower() or "test-phishy" in url.lower() or "fakebank" in url.lower() or "bank-example" in url.lower()) else "")
            else:
                feature_values.append(1 if ("phishy" in url.lower() or "test-phishy" in url.lower() or "fakebank" in url.lower() or "bank-example" in url.lower()) else 0)
    return pd.DataFrame([feature_values], columns=expected_features)

# -------------------------
# Simple permissive CORS helper (dev only)
# -------------------------
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

# -------------------------
# Prediction endpoint
# -------------------------
@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json() or {}
        url = data.get('url')
        if not url:
            return jsonify({'error': 'Missing URL'}), 400

        print("[/predict] got URL:", url)
        features = extract_features(url)
        prediction = model.predict(features)
        pred0 = int(prediction[0]) if hasattr(prediction, "__len__") else int(prediction)
        result = 'phishing' if pred0 == 1 else 'safe'
        print("[/predict] result:", result)
        return jsonify({'result': result})
    except Exception as e:
        print("Prediction error:", e)
        return jsonify({'error': str(e)}), 500

# -------------------------
# Demo pages (for presentation)
# -------------------------
DEMO_HTML = """
<!doctype html>
<html>
  <head><meta charset="utf-8"><title>Phishy Demo Page</title>
    <style>
      body{font-family:Arial,background:#f5f7fb;padding:40px}
      .box{max-width:480px;margin:0 auto;background:#fff;padding:22px;border-radius:8px;
           box-shadow:0 8px 30px rgba(0,0,0,0.08)}
      label{display:block;margin-top:8px}
      input{width:100%;padding:10px;margin-top:6px;border:1px solid #ddd;border-radius:6px}
      .notice{font-size:12px;color:#666;margin-top:12px}
    </style>
  </head>
  <body>
    <div class="box">
      <h2 style="color:#b91c1c">Phishy Demo — Sign in</h2>
      <p style="color:#333">This is a demo phishing page used only for testing PhishShield. Do NOT enter real credentials.</p>

      <form method="post" action="/demo/submit">
        <label>Email or Username</label>
        <input name="user" type="text" placeholder="user@example.com">
        <label>Password</label>
        <input name="password" type="password" placeholder="password">
        <div style="margin-top:12px">
          <button type="submit">Sign in</button>
        </div>
      </form>

      <p class="notice">Demo URL (used to trigger detection): <code>{{ request.host_url }}demo/phishy-login</code></p>
    </div>
  </body>
</html>
"""

FAKE_BANK_HTML = """
<!doctype html>
<html>
  <head><meta charset="utf-8"><title>MayBank — Dashboard</title>
    <style>
      body{font-family:Arial,background:#f3f6fb;padding:30px}
      .card{max-width:900px;margin:0 auto;background:#fff;padding:20px;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,0.06)}
      .balance{font-size:26px;font-weight:700;color:#0f172a}
      .btn{padding:10px 14px;border-radius:8px;background:#0b74de;color:#fff;text-decoration:none}
    </style>
  </head>
  <body>
    <div class="card">
      <h1>MayBank — Personal</h1>
      <p><small>Account ending ••1234</small></p>
      <div class="balance">Balance: MYR 4,859.40</div>
      <div style="margin-top:12px">
        <a class="btn" href="#">Transfer</a>
        <a class="btn" href="#" style="background:#1e293b;margin-left:8px">Statements</a>
      </div>
      <hr/>
      <h3>Recent transactions</h3>
      <ul>
        <li>12/12 — Grocery — MYR 42.00</li>
        <li>12/11 — Salary — MYR 3,200.00</li>
        <li>12/10 — Cafe — MYR 18.50</li>
      </ul>
    </div>
  </body>
</html>
"""

SAFE_HTML = """
<!doctype html>
<html><head><meta charset="utf-8"><title>Safe Demo</title></head>
<body style="font-family:Arial;padding:40px;background:#fff">
  <div style="max-width:700px;margin:0 auto">
    <h1>Example Company (Safe)</h1>
    <p>This page demonstrates a normal safe website. PhishShield should mark this as <strong>safe</strong>.</p>
  </div>
</body>
</html>
"""

@app.route("/demo/phishy-login", methods=["GET"])
def demo_phishy_login():
    return render_template_string(DEMO_HTML)

@app.route("/demo/submit", methods=["POST"])
def demo_submit():
    return "<h3>Demo submission received (not stored)</h3><p><a href='/demo/phishy-login'>Back to demo</a></p>"

@app.route("/demo/fake-bank-dashboard", methods=["GET"])
def demo_fake_bank_dashboard():
    return render_template_string(FAKE_BANK_HTML)

@app.route("/demo/safe-page", methods=["GET"])
def demo_safe_page():
    return render_template_string(SAFE_HTML)

# -------------------------
# Landing HTML (UI preserved)
# -------------------------
LANDING_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>PhishShield – Smart Phishing Detection Extension</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <style>
      :root {
        --bg: #020617;
        --bg-card: #020617;
        --bg-section: #020617;
        --accent: #f97316;
        --accent-soft: rgba(249,115,22,0.12);
        --accent-strong: #fb923c;
        --text-main: #e5e7eb;
        --text-muted: #9ca3af;
        --border-subtle: #1e293b;
        --safe: #22c55e;
        --phish: #f97316;
      }

      * {
        box-sizing: border-box;
      }

      body {
        margin: 0;
        font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
        background: radial-gradient(circle at top, #0f172a 0, #020617 55%);
        color: var(--text-main);
        scroll-behavior: smooth;
      }

      a {
        color: inherit;
        text-decoration: none;
      }

      .page {
        min-height: 100vh;
        display: flex;
        flex-direction: column;
      }

      .nav {
        max-width: 1120px;
        margin: 0 auto;
        padding: 20px 20px 8px;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }

      .nav-logo {
        display: flex;
        align-items: center;
      }

      .nav-logo-img {
        height: 50px;
        width: 50px;
        border-radius: 50%;
        object-fit: cover;
        margin-right: 12px;
        background: #020617;
      
      }

      .nav-title-main {
        font-weight: 700;
        letter-spacing: 0.03em;
        font-size: 18px;
      }

      .nav-title-sub {
        font-size: 11px;
        color: var(--text-muted);
      }

      .nav-right {
        display: flex;
        align-items: center;
        gap: 18px;
      }

      .nav-menu {
        display: flex;
        align-items: center;
        gap: 18px;
        font-size: 13px;
      }

      .nav-menu a {
        color: var(--text-muted);
        text-decoration: none;
        position: relative;
        padding-bottom: 2px;
      }

      .nav-menu a:hover {
        color: var(--text-main);
      }

      .nav-menu a::after {
        content: "";
        position: absolute;
        left: 0;
        bottom: 0;
        height: 1px;
        width: 0;
        background: var(--accent);
        transition: width 0.18s ease-out;
      }

      .nav-menu a:hover::after {
        width: 100%;
      }

      .nav-download-btn {
        padding: 7px 14px;
        border-radius: 999px;
        border: none;
        background: var(--accent);
        color: #020617;
        font-weight: 600;
        font-size: 12px;
        cursor: pointer;
        white-space: nowrap;
      }

      .nav-download-btn:hover {
        background: var(--accent-strong);
      }

      .chip {
        font-size: 11px;
        padding: 4px 10px;
        border-radius: 999px;
        border: 1px solid rgba(148,163,184,0.35);
        color: var(--text-muted);
      }

      .hero {
        max-width: 1120px;
        margin: 0 auto;
        padding: 20px;
        display: grid;
        grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
        gap: 28px;
        align-items: center;
      }

      @media (max-width: 900px) {
        .hero {
          grid-template-columns: minmax(0, 1fr);
          padding-bottom: 10px;
        }

        .nav-right {
          gap: 10px;
        }

        .nav-menu {
          display: none; /* simple: hide menu on very small screens */
        }
      }

      .hero-left-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 2px 10px;
        border-radius: 999px;
        background: rgba(15,23,42,0.9);
        border: 1px solid rgba(148,163,184,0.3);
        font-size: 11px;
        color: var(--text-muted);
        margin-bottom: 10px;
      }

      .hero-left-eyebrow span.badge {
        padding: 3px 8px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-weight: 600;
        font-size: 10px;
      }

      .hero-title {
        font-size: clamp(30px, 3.1vw, 36px);
        font-weight: 700;
        letter-spacing: 0.02em;
        margin-bottom: 10px;
      }

      .hero-gradient {
        background: linear-gradient(90deg, #f97316, #e5e7eb);
        -webkit-background-clip: text;
        color: transparent;
      }

      .hero-subtitle {
        font-size: 14px;
        color: var(--text-muted);
        max-width: 520px;
        line-height: 1.6;
        margin-bottom: 18px;
      }

      .hero-cta-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px;
        margin-bottom: 14px;
      }

      .btn-primary {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 9px 18px;
        border-radius: 999px;
        border: none;
        background: var(--accent);
        color: #020617;
        font-weight: 600;
        font-size: 13px;
        cursor: pointer;
      }

      .btn-primary:hover {
        background: var(--accent-strong);
      }

      .btn-secondary-link {
        font-size: 12px;
        color: var(--text-muted);
        text-decoration: underline;
        cursor: pointer;
      }

      .hero-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        font-size: 11px;
        color: var(--text-muted);
      }

      .hero-pill {
        padding: 4px 8px;
        border-radius: 999px;
        background: rgba(15,23,42,0.85);
        border: 1px solid rgba(30,64,175,0.45);
      }

      .hero-right-card {
        background: rgba(15,23,42,0.94);
        border-radius: 18px;
        padding: 18px 18px 14px;
        border: 1px solid rgba(148,163,184,0.35);
        box-shadow: 0 18px 50px rgba(15,23,42,0.8);
      }

      .hero-right-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
      }

      .hero-right-title {
        font-size: 13px;
        font-weight: 600;
      }

      .hero-right-chip {
        font-size: 11px;
        color: var(--text-muted);
      }

      .hero-risk-tag {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 3px 8px;
        border-radius: 999px;
        background: rgba(34,197,94,0.13);
        color: var(--safe);
        font-size: 11px;
        margin-bottom: 6px;
      }

      .hero-url-box {
        margin-top: 8px;
        margin-bottom: 10px;
        font-size: 11px;
        padding: 8px 10px;
        border-radius: 10px;
        background: #020617;
        border: 1px solid rgba(30,64,175,0.5);
        color: var(--text-muted);
        word-break: break-all;
      }

      .hero-detection-summary {
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid rgba(30,64,175,0.35);
        font-size: 11px;
      }

      .summary-item {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 4px;
        color: var(--text-muted);
      }

      .summary-dot {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #22c55e;
      }

      .hero-right-buttons {
        display: flex;
        gap: 10px;
        margin-top: 10px;
      }

      .btn-safe {
        flex: 1;
        padding: 7px 10px;
        border-radius: 999px;
        border: none;
        font-size: 12px;
        background: #020617;
        color: var(--text-main);
        border: 1px solid rgba(148,163,184,0.4);
        cursor: pointer;
      }

      .btn-safe-primary {
        background: #020617;
        border: 1px solid #020617;
        box-shadow: inset 0 0 0 1px rgba(15,23,42,1);
      }

      .btn-safe-primary:hover {
        border-color: var(--accent);
      }

      /* MAIN CONTENT SECTIONS */

      .sections {
        max-width: 1120px;
        margin: 0 auto;
        padding: 10px 20px 40px;
        display: grid;
        grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
        gap: 18px;
      }

      @media (max-width: 900px) {
        .sections {
          grid-template-columns: minmax(0, 1fr);
        }
      }

      .card-section {
        background: rgba(15,23,42,0.94);
        border-radius: 16px;
        padding: 16px 16px 14px;
        border: 1px solid rgba(30,64,175,0.5);
      }

      .card-section h2 {
        font-size: 14px;
        margin: 0 0 4px;
      }

      .card-section p {
        font-size: 12px;
        color: var(--text-muted);
        margin: 0 0 10px;
      }

      .features-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0,1fr));
        gap: 10px;
        margin-top: 8px;
      }

      @media (max-width: 600px) {
        .features-grid {
          grid-template-columns: minmax(0, 1fr);
        }
      }

      .feature-item {
        padding: 8px 8px;
        border-radius: 10px;
        background: rgba(15,23,42,0.95);
        border: 1px dashed rgba(148,163,184,0.35);
        font-size: 11px;
      }

      .feature-label {
        font-weight: 600;
        font-size: 11px;
        margin-bottom: 2px;
      }

      .steps-list {
        margin: 8px 0 0;
        padding-left: 16px;
        font-size: 12px;
        color: var(--text-muted);
      }

      .steps-list li {
        margin-bottom: 4px;
      }

      .reports-table-wrapper {
        margin-top: 8px;
        max-height: 220px;
        overflow: auto;
        border-radius: 10px;
        border: 1px solid rgba(30,64,175,0.5);
      }

      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 11px;
      }

      th, td {
        padding: 6px 8px;
        white-space: nowrap;
      }

      thead {
        background: #020617;
        position: sticky;
        top: 0;
        z-index: 1;
      }

      th {
        text-align: left;
        color: var(--text-muted);
        border-bottom: 1px solid rgba(30,64,175,0.6);
        font-weight: 500;
      }

      tbody tr:nth-child(even) {
        background: rgba(15,23,42,0.6);
      }

      tbody tr:nth-child(odd) {
        background: rgba(15,23,42,0.9);
      }

      .tag-safe {
        color: var(--safe);
      }

      .tag-phish {
        color: var(--phish);
      }

      .footer {
        text-align: center;
        padding: 10px 20px 18px;
        font-size: 11px;
        color: var(--text-muted);
      }
    </style>
  </head>
  <body>
    <div class="page">
      <!-- NAV -->
      <div class="nav">
        <div class="nav-logo">
          <!-- logo.png from static folder -->
          <img
            src="{{ url_for('static', filename='logo.png') }}"
            class="nav-logo-img"
            alt="PhishShield logo"
          >
          <div>
            <div class="nav-title-main">PHISHSHIELD</div>
            <div class="nav-title-sub">Browser Phishing Protection</div>
          </div>
        </div>
        <div class="nav-right">
          <div class="nav-menu">
            <a href="#home">Home</a>
            <a href="#how-it-works">How it Works</a>
            <a href="#reports">Reports</a>
            <a href="#contact">Contact</a>
          </div>
          <a href="/download" class="nav-download-btn">⬇ Download</a>
        </div>
      </div>

      <!-- HERO (HOME) -->
      <section class="hero" id="home">
        <div>
          <div class="hero-left-eyebrow">
            <span class="badge">NEW</span>
            Real-time alerts while you browse
          </div>
          <h1 class="hero-title">
            Stop phishing sites <span class="hero-gradient">before</span> they steal your data.
          </h1>
          <p class="hero-subtitle">
            PhishShield is a Chrome extension that analyses URLs and page patterns in real time,
            warning you when a website looks suspicious — before you enter your passwords or card details.
          </p>
          <div class="hero-cta-row">
            <a href="/download" class="btn-primary">⬇ Download Extension (.zip)</a>
            <span class="btn-secondary-link">How to install as unpacked extension</span>
          </div>
          <div class="hero-pills">
            <div class="hero-pill">✔ Real-time URL scanning</div>
            <div class="hero-pill">✔ Popup alerts for risky sites</div>
            <div class="hero-pill">✔ False-positive reporting</div>
          </div>
        </div>

        <div class="hero-right-card">
          <div class="hero-right-header">
            <div>
              <div class="hero-right-title">PhishShield Alert Preview</div>
              <div class="hero-right-chip">How the extension looks in your browser</div>
            </div>
          </div>
          <div class="hero-risk-tag">
            <span>●</span> Safe website detected
          </div>
          <div class="hero-url-box">
            https://www.mybank-example.com/login
          </div>
          <div class="hero-detection-summary">
            <div class="summary-item">
              <div class="summary-dot"></div>
              <span>No suspicious keywords or domain patterns found.</span>
            </div>
            <div class="summary-item">
              <div class="summary-dot"></div>
              <span>Valid HTTPS connection.</span>
            </div>
          </div>
          <div class="hero-right-buttons">
            <button class="btn-safe btn-safe-primary">OK, Continue Browsing</button>
            <button class="btn-safe">Report False Positive</button>
          </div>
        </div>
      </section>

      <!-- MAIN SECTIONS (HOW IT WORKS + REPORTS) -->
      <section class="sections" id="how-it-works">
        <div class="card-section">
          <h2>How PhishShield Works</h2>
          <p>
            The extension sends only the URL to a local machine-learning model running on your computer.
            No passwords or form data are collected.
          </p>
          <ul class="steps-list">
            <li>1. You visit a website in Chrome.</li>
            <li>2. PhishShield extracts URL features and sends them to the local Flask API.</li>
            <li>3. The ML model predicts whether the site is <span class="tag-phish">phishing</span> or <span class="tag-safe">safe</span>.</li>
            <li>4. A popup appears warning you if the site looks dangerous.</li>
          </ul>

          <div class="features-grid">
            <div class="feature-item">
              <div class="feature-label">Real-time Detection</div>
              <div>Every new tab is scanned automatically while you browse.</div>
            </div>
            <div class="feature-item">
              <div class="feature-label">User Reporting</div>
              <div>Use <em>Report False Positive</em> to help improve the model.</div>
            </div>
            <div class="feature-item">
              <div class="feature-label">Local Model</div>
              <div>Your data never leaves your machine — ideal for student projects.</div>
            </div>
            <div class="feature-item">
              <div class="feature-label">Accessibility First</div>
              <div>Clear colour contrast, large buttons and keyboard-friendly design.</div>
            </div>
          </div>
        </div>

        <div class="card-section" id="reports">
          <h2>Recent User Reports</h2>
          <p>These entries are logged whenever a user reports a false positive from the browser extension.</p>

          <div class="reports-table-wrapper">
            {% if rows %}
              <table>
                <thead>
                  <tr>
                    <th>Time (UTC)</th>
                    <th>URL</th>
                    <th>Model</th>
                    <th>User Marked</th>
                  </tr>
                </thead>
                <tbody>
                  {% for r in rows %}
                    <tr>
                      <td>{{ r[0] }}</td>
                      <td>{{ r[1] }}</td>
                      <td class="{{ 'tag-phish' if r[2] == 'phishing' else 'tag-safe' }}">
                        {{ r[2] }}
                      </td>
                      <td>{{ r[3] }}</td>
                    </tr>
                  {% endfor %}
                </tbody>
              </table>
            {% else %}
              <p style="font-size:12px; color: var(--text-muted); margin: 10px 0 2px;">
                No reports have been submitted yet.
              </p>
            {% endif %}
          </div>
        </div>
      </section>

      <footer class="footer" id="contact">
        PhishShield – academic phishing detection prototype for coursework use.
        Extension and website run locally on your machine.
      </footer>
    </div>
  </body>
</html>
"""

# -------------------------
# Home route (renders original UI; show last 10 report rows)
# -------------------------
@app.route("/")
def home():
    rows = []
    if os.path.exists(REPORT_FILE):
        try:
            with open(REPORT_FILE, newline='', encoding="utf-8") as f:
                reader = csv.reader(f)
                rows = list(reader)[-10:]
        except Exception as e:
            print("Error reading reports.csv:", e)
            rows = []
    return render_template_string(LANDING_HTML, rows=rows)

# -------------------------
# Download extension zip
# -------------------------
@app.route("/download")
def download():
    if not os.path.exists(EXT_ZIP_PATH):
        print("Download error: file not found at", EXT_ZIP_PATH)
        return "Extension file not found on server.", 404
    print("Sending ZIP file:", EXT_ZIP_PATH)
    return send_file(EXT_ZIP_PATH, as_attachment=True)

# -------------------------
# Report endpoint (extension calls this)
# -------------------------
@app.route("/report", methods=["POST"])
def report():
    try:
        data = request.get_json() or {}
        url = data.get("url", "")
        model_result = data.get("model_result", "")
        user_marked = data.get("user_marked", "")  # e.g. "false_positive"

        ts = datetime.now(timezone.utc).isoformat(timespec="seconds") + "Z"

        print("[/report] got:", ts, url, model_result, user_marked)

        with open(REPORT_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([ts, url, model_result, user_marked])

        # Always return HTTP 200 so extension treats it as success
        return jsonify({"status": "ok"}), 200

    except Exception as e:
        print("Error in /report:", e)
        return jsonify({"status": "error", "message": str(e)}), 200

# -------------------------
# Generate demo reports (for presentation)
# -------------------------
@app.route("/generate-demo-reports", methods=["GET"])
def generate_demo_reports():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds") + "Z"
    examples = [
        [now, "http://127.0.0.1:5000/demo/phishy-login", "phishing", "false_positive"],
        [now, "https://www.google.com", "safe", "correct"],
        [now, "http://test-phishy-site.com/login", "phishing", "correct"],
        [now, "https://mybank-example.com/dashboard", "safe", "false_negative"],
    ]
    try:
        with open(REPORT_FILE, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for r in examples:
                w.writerow(r)
        return jsonify({"status": "ok", "written": len(examples)}), 200
    except Exception as e:
        print("Failed to write demo reports:", e)
        return jsonify({"status": "error", "message": str(e)}), 500

# -------------------------
# Start the server
# -------------------------
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
