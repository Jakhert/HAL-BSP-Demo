import sys
import json
import math
import time
import socket
from collections import deque
import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# Uruchomienie:
#   python telemetry_ui.py          -> Auto-wykrywanie (COM fizyczny > Renode TCP > oczekiwanie)
#   python telemetry_ui.py --demo   -> To samo, ale z awaryjnym generatorem fal gdy brak zrodel
#   python telemetry_ui.py COM4     -> Wymuszenie konkretnego portu COM (z fallbackiem do Renode)

args = sys.argv[1:]
allow_demo_fallback = "--demo" in args
forced_port = next((a for a in args if a.upper().startswith("COM") or a.startswith("/dev/")), None)

RENODE_HOST = "127.0.0.1"
RENODE_PORT = 3456

history_len = 60
ax_data = deque([0.0] * history_len, maxlen=history_len)
ay_data = deque([0.0] * history_len, maxlen=history_len)
az_data = deque([9.81] * history_len, maxlen=history_len)

fig, ax = plt.subplots(figsize=(10, 5.5))
fig.canvas.manager.set_window_title("HAL / BSP Live Telemetry Dashboard (Hot-Swap)")

line_x, = ax.plot(ax_data, label="Accel X [m/s^2]", color="#0284C7", linewidth=2)
line_y, = ax.plot(ay_data, label="Accel Y [m/s^2]", color="#0D9488", linewidth=2)
line_z, = ax.plot(az_data, label="Accel Z [m/s^2]", color="#D97706", linewidth=2)

ax.set_ylim(-15, 15)
ax.set_ylabel("Przyspieszenie [m/s^2]", fontsize=10, fontweight="bold")
ax.set_xlabel("Ostatnie 60 probek (czas)", fontsize=10)
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="upper right")

info_text = ax.text(
    0.02, 0.90, "Inicjalizacja: szukanie Renode (TCP:3456) lub Arduino (USB COM)...",
    transform=ax.transAxes, fontsize=9.5, fontweight="bold",
    bbox=dict(facecolor="white", alpha=0.9, edgecolor="#CBD5E1")
)

# Stan polaczen
ser = None
sock = None
sock_buf = ""
last_reconnect_try = 0.0
start_time = time.time()

def find_arduino_port():
    if forced_port:
        ports = [p.device for p in serial.tools.list_ports.comports()]
        return forced_port if forced_port in ports else None
    for p in serial.tools.list_ports.comports():
        desc = (p.description or "").lower()
        hwid = (p.hwid or "").lower()
        # Arduino Nano 33 BLE (VID 2341) lub ogolne urzadzenie USB CDC
        if "2341" in hwid or "2fe3" in hwid or "arduino" in desc or "usb serial" in desc or "urzadzenie szeregowe usb" in desc:
            return p.device
    return None

def close_serial():
    global ser
    if ser is not None:
        try:
            ser.close()
        except Exception:
            pass
        ser = None

def close_socket():
    global sock, sock_buf
    if sock is not None:
        try:
            sock.close()
        except Exception:
            pass
        sock = None
        sock_buf = ""

def apply_telemetry(data, source_tag):
    ax_data.append(data.get("ax", 0.0))
    ay_data.append(data.get("ay", 0.0))
    az_data.append(data.get("az", 0.0))

    status = "ALARM PRZECHYLU!" if data.get("alarm") else "OK"
    info_text.set_text(
        f"[{source_tag}] Board: {data.get('board')}\n"
        f"BSP IMU: {data.get('imu_driver')} | Temp: {data.get('temp_driver')} ({data.get('temp')} C) | Status: {status}"
    )

def parse_json_line(raw, source_tag):
    raw = raw.strip()
    if raw.startswith("{") and raw.endswith("}"):
        try:
            apply_telemetry(json.loads(raw), source_tag)
            return True
        except Exception:
            pass
    return False

def update(frame):
    global ser, sock, sock_buf, last_reconnect_try
    now = time.time()

    # 1. PRIORYTET 1: Fizyczne Arduino przez USB COM
    if ser is None and (now - last_reconnect_try) > 1.0:
        port = find_arduino_port()
        if port:
            try:
                ser = serial.Serial(port, 115200, timeout=0.05)
                ser.dtr = True
                close_socket()  # Przelaczamy z Renode na fizyczna plytke
            except Exception:
                ser = None

    if ser is not None:
        try:
            while ser.in_waiting:
                raw = ser.readline().decode("utf-8", errors="ignore")
                parse_json_line(raw, f"USB HW: {ser.port}")
            line_x.set_ydata(ax_data)
            line_y.set_ydata(ay_data)
            line_z.set_ydata(az_data)
            return line_x, line_y, line_z, info_text
        except Exception:
            # Odlaczono kabel USB -> wracamy do Renode/Demo
            close_serial()

    # 2. PRIORYTET 2: Symulator Renode (TCP localhost:3456)
    if sock is None and (now - last_reconnect_try) > 1.0:
        last_reconnect_try = now
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.15)
            s.connect((RENODE_HOST, RENODE_PORT))
            s.setblocking(False)
            sock = s
        except Exception:
            sock = None

    if sock is not None:
        try:
            chunk = sock.recv(1024).decode("utf-8", errors="ignore")
            if chunk == "":
                close_socket()
            else:
                sock_buf += chunk
                while "\n" in sock_buf:
                    line, sock_buf = sock_buf.split("\n", 1)
                    parse_json_line(line, "RENODE SIM")
                line_x.set_ydata(ax_data)
                line_y.set_ydata(ay_data)
                line_z.set_ydata(az_data)
                return line_x, line_y, line_z, info_text
        except BlockingIOError:
            line_x.set_ydata(ax_data)
            line_y.set_ydata(ay_data)
            line_z.set_ydata(az_data)
            return line_x, line_y, line_z, info_text
        except Exception:
            close_socket()

    # 3. PRIORYTET 3: Awaryjny tryb --demo (gdy nie ma ani USB, ani Renode)
    if allow_demo_fallback:
        t = now - start_time
        sim_ax = round(5.5 * math.sin(t * 2.0), 2)
        sim_ay = round(3.0 * math.cos(t * 1.3), 2)
        sim_az = round(9.81 - abs(sim_ax) * 0.35, 2)
        fake_packet = {
            "board": "arduino_nano_33_ble@rev2 (FALLBACK DEMO)",
            "imu_driver": "bmi270",
            "temp_driver": "hs3003",
            "ax": sim_ax,
            "ay": sim_ay,
            "az": sim_az,
            "temp": round(23.5 + 0.2 * math.sin(t * 0.5), 1),
            "alarm": abs(sim_ax) > 4.5 or abs(sim_ay) > 4.5
        }
        apply_telemetry(fake_packet, "DEMO BACKUP")
    else:
        info_text.set_text("Oczekiwanie na Renode (TCP:3456) lub podpiecie Arduino USB...")

    line_x.set_ydata(ax_data)
    line_y.set_ydata(ay_data)
    line_z.set_ydata(az_data)
    return line_x, line_y, line_z, info_text

ani = FuncAnimation(fig, update, interval=100, blit=False)
plt.tight_layout()
plt.show()
