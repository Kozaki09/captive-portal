from flask import Flask, request, redirect, send_from_directory, render_template, session, url_for
from datetime import datetime
import csv, subprocess, os, ipaddress, time, threading

app = Flask(__name__)
app.secret_key = 'change-this-secret-key'

# Configuration
DEBUG_MODE = True

AP_NETWORK = ipaddress.ip_network("192.168.4.0/24")
AUTHORIZED_MACS = {}
SESSION_TIMEOUT = 120

LOG_DIR = "logs"
ACCESS_LOG_CSV = os.path.join(LOG_DIR, "access_log.csv")
ACCESS_LOG_TXT = os.path.join(LOG_DIR, "access_log.txt")

PORTAL_TYPE = "login"
BOGUS_NETWORK = {
    'name': "Free WiFi",
    'provider': "Campus Access System",
}

os.makedirs(LOG_DIR, exist_ok=True)

# -------------------------------------------------
# NETWORK STATE
# -------------------------------------------------

def get_active_macs():
    macs = set()
    try:
        with open("/var/lib/misc/dnsmasq.leases", "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    macs.add(parts[1])
    except FileNotFoundError:
        pass
    return macs


def get_mac(ip):
    try:
        result = subprocess.check_output(["arp", "-n", ip]).decode()
        for line in result.split("\n"):
            if ip in line:
                return line.split()[2]
    except:
        pass
    return "Unknown"


def is_ap_client():
    try:
        client_ip = ipaddress.ip_address(request.remote_addr)
        return client_ip in AP_NETWORK
    except ValueError:
        return False


# -------------------------------------------------
# BACKGROUND REAPER
# -------------------------------------------------

def session_reaper():
    while True:
        now = time.time()

        for mac in list(AUTHORIZED_MACS.keys()):
            last_seen = AUTHORIZED_MACS[mac]

            if now - last_seen > SESSION_TIMEOUT:
                print(f"[TIMEOUT REVOKE] {mac}")
                AUTHORIZED_MACS.pop(mac, None)

        time.sleep(5)


# -------------------------------------------------
# FLASK HOOK
# -------------------------------------------------

@app.before_request
def enforce_rule():
    if request.endpoint is None or request.endpoint == 'static':
        return

    if not is_ap_client():
        return

    mac = get_mac(request.remote_addr).lower().strip()

    now = time.time()

    if mac in AUTHORIZED_MACS:
        AUTHORIZED_MACS[mac] = now

        if request.endpoint != 'rickroll':
            return redirect(url_for('rickroll'))
        return

    if request.endpoint not in ('portal', 'static'):
        return redirect(url_for('portal'))


# -------------------------------------------------
# ROUTES
# -------------------------------------------------

@app.route("/dashboard")
def dashboard():
    if is_ap_client():
        return redirect('/portal')

    logs = []

    if os.path.exists(ACCESS_LOG_CSV):
        with open(ACCESS_LOG_CSV) as f:
            reader = csv.DictReader(f)
            logs = list(reader)[-50:]

    unique_macs = set(row.get('mac') for row in logs if row.get('mac') not in (None, "Unknown"))

    return render_template(
        "dashboard.html",
        logs=logs[::-1],
        device_count=len(unique_macs)
    )


@app.route("/portal", methods=["GET", "POST"])
def portal():
    if request.method == "POST":
        client_ip = request.remote_addr
        mac_addr = get_mac(client_ip).lower().strip()
        timestamp = datetime.now()

        if PORTAL_TYPE == "login":
            username = request.form.get("username", "Unknown")
            action = "Submitted Form"
            
        else:
            username = "Unknown"
            action = "Agree to Consent"

        # LOG TXT
        with open(ACCESS_LOG_TXT, "a") as f:
            f.write(f"{timestamp} | IP: {client_ip} | MAC: {mac_addr} | User: {username} | Action: {action}\n")

        # LOG CSV
        file_exists = os.path.exists(ACCESS_LOG_CSV)
        with open(ACCESS_LOG_CSV, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=['timestamp', 'ip', 'mac', 'username', 'action'])
            if not file_exists:
                writer.writeheader()

            writer.writerow({
                'timestamp': timestamp,
                'ip': client_ip,
                'mac': mac_addr,
                'username': username,
                'action': action
            })

        # AUTHORIZE DEVICE
        AUTHORIZED_MACS[mac_addr] = time.time()

        return redirect(url_for('rickroll'))

    if PORTAL_TYPE == "login":
        return render_template("portal_login.html", bogus_network=BOGUS_NETWORK)
    else:
        return render_template("portal_consent.html", bogus_network=BOGUS_NETWORK)


@app.route("/")
def root():
    return redirect(url_for('portal'))


@app.route("/rickroll")
def rickroll():
    return render_template("rickroll.html")


@app.route("/video")
def video():
    return send_from_directory(
        "static",
        "rickroll.mp4",
        mimetype="video/mp4"
    )


@app.route('/<path:path>')
def catch_all(path):
    return redirect(url_for('portal'))


# -------------------------------------------------
# STARTUP
# -------------------------------------------------

if __name__ == "__main__":
    threading.Thread(target=session_reaper, daemon=True).start()
    app.run(host="0.0.0.0", port=80, debug=DEBUG_MODE)