import sys
import json
import serial
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from collections import deque

if len(sys.argv) < 2:
    print("Uzycie: python telemetry_ui.py <PORT_COM> (np. COM4)")
    sys.exit(1)

port_name = sys.argv[1]
ser = serial.Serial(port_name, 115200, timeout=0.1)

history_len = 50
ax_data = deque([0.0]*history_len, maxlen=history_len)
ay_data = deque([0.0]*history_len, maxlen=history_len)
az_data = deque([9.81]*history_len, maxlen=history_len)

fig, ax = plt.subplots(figsize=(9, 5))
fig.canvas.manager.set_window_title("HAL / BSP Live Telemetry Dashboard")

line_x, = ax.plot(ax_data, label="Accel X [m/s²]", color="#0284C7", linewidth=2)
line_y, = ax.plot(ay_data, label="Accel Y [m/s²]", color="#0D9488", linewidth=2)
line_z, = ax.plot(az_data, label="Accel Z [m/s²]", color="#D97706", linewidth=2)

ax.set_ylim(-15, 15)
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="upper right")

info_text = ax.text(0.02, 0.92, "Oczekiwanie na dane z plytki...", transform=ax.transAxes,
                    fontsize=10, fontweight="bold", bbox=dict(facecolor="white", alpha=0.85))

def update(frame):
    while ser.in_waiting:
        try:
            raw = ser.readline().decode("utf-8", errors="ignore").strip()
            if raw.startswith("{") and raw.endswith("}"):
                data = json.loads(raw)
                ax_data.append(data.get("ax", 0.0))
                ay_data.append(data.get("ay", 0.0))
                az_data.append(data.get("az", 0.0))

                status = "ALARM PRZECHYLU!" if data.get("alarm") else "OK"
                info_text.set_text(
                    f"Board: {data.get('board')} | "
                    f"BSP IMU Driver: {data.get('imu_driver')} | "
                    f"Temp Driver: {data.get('temp_driver')} ({data.get('temp')}°C) | "
                    f"Status: {status}"
                )
        except Exception:
            pass

    line_x.set_ydata(ax_data)
    line_y.set_ydata(ay_data)
    line_z.set_ydata(az_data)
    return line_x, line_y, line_z, info_text

ani = FuncAnimation(fig, update, interval=100, blit=False)
plt.tight_layout()
plt.show()
