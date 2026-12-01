import math, time, threading, json
import clr
clr.AddReference("System")
from System.Net import IPAddress
from System.Net.Sockets import TcpListener
from System.Text import Encoding

imu1 = self.Machine['sysbus.twi1.lsm9ds1_imu_rev1']

clients = []
clients_lock = threading.Lock()

def tcp_server():
    listener = TcpListener(IPAddress.Any, 3456)
    listener.Start()
    while True:
        client = listener.AcceptTcpClient()
        with clients_lock:
            clients.append(client.GetStream())

def feed_and_stream():
    t = 0.0
    while True:
        imu1.AccelerationX = round(5.5 * math.sin(2.0 * t), 3)
        imu1.AccelerationY = round(3.0 * math.cos(1.3 * t), 3)
        imu1.AccelerationZ = round(9.81 - abs(imu1.AccelerationX) * 0.35, 3)
        imu1.Temperature = round(23.5 + 1.5 * math.sin(0.5 * t), 2)

        ax = float(imu1.AccelerationX)
        ay = float(imu1.AccelerationY)
        az = float(imu1.AccelerationZ)
        temp = float(imu1.Temperature)

        payload = json.dumps({
            "board": "arduino_nano_33_ble (Renode)",
            "imu_driver": "lsm9ds1",
            "temp_driver": "lsm9ds1",
            "ax": ax,
            "ay": ay,
            "az": az,
            "temp": temp,
            "alarm": abs(ax) > 4.5 or abs(ay) > 4.5
        }) + "\n"
        raw = Encoding.UTF8.GetBytes(payload)

        with clients_lock:
            dead = []
            for stream in clients:
                try:
                    stream.Write(raw, 0, len(raw))
                except Exception:
                    dead.append(stream)
            for d in dead:
                clients.remove(d)

        t += 0.05
        time.sleep(0.1)

t_srv = threading.Thread(target=tcp_server)
t_srv.daemon = True
t_srv.start()

t_feed = threading.Thread(target=feed_and_stream)
t_feed.daemon = True
t_feed.start()
