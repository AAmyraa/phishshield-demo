# 🛡️ PhishShield – Browser Phishing Detection System

PhishShield is a cybersecurity project that demonstrates **real-time phishing detection** using a Chrome extension and a local machine-learning model.  
It was developed for an academic **Cybersecurity Major Project**.

The system includes:
- A **Chrome Extension** that scans URLs.
- A **Flask Server** (or EXE version) that predicts phishing.
- A **Demo phishing website** for presentations.
- A **Reporting dashboard** for tracking false positives/negatives.

---

# 📦 Features

### ✔ Real-time URL Scanning
Monitors every new tab automatically.

### ✔ Popup Warning System
Alerts users when URLs appear suspicious.

### ✔ Local Machine Learning Model
Your data never leaves your computer.

### ✔ Built-in Demo Phishing Pages  
Created specifically for classroom demos.

### ✔ Reporting System  
Users can report false positives/negatives — stored in `reports.csv`.

---

# 🚀 How to Run the Project

You can run PhishShield in **two ways**:

---

# 🟩 OPTION A — Run Using the EXE (Recommended for Users)

### 1️⃣ Go to:
dist/server/
### 2️⃣ Run the server by double-clicking:A black terminal will open and automatically start the local API at:
http://127.0.0.1:5000/

No Python is required.

---

# 🧩 Install the Chrome Extension

1. Open Chrome  
2. Go to:chrome://extensions
3. Enable **Developer Mode**  
4. Click **Load Unpacked**  
5. Select the folder:phishing_extension
 The extension is now installed and active.

---

# 🧪 Test Phishing Detection (Demo)

### 1️⃣ Visit the built-in phishing demo page:http://127.0.0.1:5000/demo/phishy-login
### 2️⃣ What should happen?
- The extension detects “phishy-login”  
- A **Phishing Detected** popup appears  
- You can click:
  - **Go Back to Safety**
  - **Proceed Anyway**
  - **Report False Positive**

This is perfect for your presentation.

---

# 📊 View User Reports

Whenever someone reports a false-positive or false-negative, it is saved into:reports.csv
To view the report dashboard:http://127.0.0.1:5000/#reports


The latest 10 reports are displayed nicely inside the web UI.

---

# 🟦 OPTION B — Run Using Python (Developer Mode)

If someone prefers running the server manually:

### 1️⃣ Install dependencies
pip install flask pandas joblib

2️⃣ Run the server
python server.py

3️⃣ Visit the dashboard
http://127.0.0.1:5000/

📂 Folder Structure
phishshield-demo/
│
├── server.py                     # Main Flask backend
├── phishing_model.pkl            # ML model (joblib)
├── phishing_extension/           # Chrome extension folder
├── phishing_test/                # Fake phishing pages
├── static/                       # Logo + UI visuals
│
├── dist/server/server.exe        # Standalone EXE build
│
├── reports.csv                   # Stores user reports
├── phishing.csv                  # Dataset
│
└── README.md                     # You're reading this :)

Academic Notes

This project was built to demonstrate:

Browser extension development

Machine-learning phishing detection

Secure API communication

False-positive/false-negative analysis

Cybersecurity awareness and prevention

⚠️ This is an academic prototype — not intended for real-world security deployment.

🛡️ Thank you for using PhishShield!
