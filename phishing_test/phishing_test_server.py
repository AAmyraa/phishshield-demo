from flask import Flask, send_file

app = Flask(__name__)

@app.route("/phishy-login")
def fake_login():
    return send_file("fake_phish.html")

if __name__ == "__main__":
    app.run(port=8000)
