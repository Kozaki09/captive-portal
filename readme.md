# 🧪 Raspberry Pi Captive Portal Lab

## 📌 Overview

This project simulates a **rogue access point (AP)** with a captive portal for educational infosec purposes.

### Features
- Fake WiFi Access Point
- Captive Portal (Login / Consent)
- Input Logging (IP, MAC, username)
- Honeypot (device tracking)
- DNS Spoofing
- Payload delivery (local video)
- Session control (auto-expire)

## 🏗️ Architecture

    Client Device
    ↓
    WiFi AP (hostapd - wlan0)
    ↓
    DHCP + DNS (dnsmasq)
    ↓
    Flask Server (Portal Logic)
    ↓
    Logs / State Storage

## 🧩 Components

- hostapd → Access Point
- dnsmasq → DHCP + DNS
- Flask → Web portal backend
- systemd → Service management
- ntpdate / timedatectl → Time sync

## 🌐 Network Configuration

### Interfaces
| Interface | Role |
|----------|------|
| wlan0 | Access Point |
| wlan1 | Internet (optional) |

### AP Settings
- SSID: `Free WiFi` (configurable)
- Mode: 2.4GHz
- Security: Open

### DHCP Range
    192.168.4.10 – 192.168.4.100

### Gateway
192.168.4.1


### DNS Redirect (Captive Trigger)
    address=/captive.apple.com/192.168.4.1
    address=/connectivitycheck.gstatic.com/192.168.4.1
    address=/neverssl.com/192.168.4.1
    address=/www.google.com/192.168.4.1
    address=/www.facebook.com/192.168.4.1

## 🧠 Captive Portal Flow

    Client connects
    ↓
    DNS redirect → Pi
    ↓
    Flask intercepts
    ↓
    /portal page
    ↓
    User submits form / consent
    ↓
    Authorized
    ↓
    Redirect → /rickroll

## 🔐 Session System

### Model: TTL (Time-Based Expiration)
``AUTHORIZED_MACS = {mac_address: last_seen_timestamp}``


### Behavior
- User accepts portal → authorized
- Active usage → timer refresh
- Idle → expires after timeout
- Reconnect → must re-authenticate

### Timeout
    SESSION_TIMEOUT = 60  # seconds

### Background Processes
Session Reaper
- Runs every 5 seconds
- Removes inactive clients
- Network Time Sync (Optional)
- Detects internet on wlan1
- Syncs system time via NTP

## 📊 Logging
- #### TXT Log
    `timestamp | IP | MAC | username | action`

- #### CSV Log
    `timestamp,ip,mac,username,action`

- #### Location
    `/logs/access_log.txt`<br>
    `/logs/access_log.csv`<br>

## 🎯 Honeypot Features
- Counts unique devices (MAC)
- Logs connection attempts
- Tracks repeated interactions

## 🎥 Payload
- Local video served via `/video`
- Displayed on `/rickroll`

## 🚀 Deployment
- #### Start Services
    `sudo systemctl start hostapd` <br>
    `sudo systemctl start dnsmasq` <br>

- #### Run Flask App
    `sudo python3 app.py`

## 🧪 Testing

#### 1. Captive Portal Trigger
- Connect phone 
- Check auto popup

#### 2. Session Expiry
- Connect -> accept
- Disconnect
- Wait ~60s
- Reconnect -> should show portal again

#### 3. Logging
- Submit input
- Verify logs

#### 4. DNS Spoof
- Visit http://neverssl.com
- Should redirect to portal

## ⚠️ Limitations 

- HTTPS cannot be intercepted (HSTS)
- DNS  spoofing only works on HTTP
- MAC randomization may affect tracking      
