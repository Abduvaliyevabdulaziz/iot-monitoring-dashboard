import json
import os
import threading
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template_string


TOPICS = (
    "arduino/thermo",
    "arduino/distance",
    "arduino/knob",
    "arduino/movement",
    "arduino/buttons",
)


class SensorStore:
    def __init__(self):
        self._lock = threading.RLock()
        self._sensors = {topic: None for topic in TOPICS}
        self._mqtt_status = "disconnected"
        self._mqtt_detail = "MQTT client is starting"

    def update(self, topic, payload):
        if topic not in TOPICS:
            return False
        with self._lock:
            self._sensors[topic] = payload
        return True

    def set_status(self, status, detail):
        with self._lock:
            self._mqtt_status = status
            self._mqtt_detail = detail

    def snapshot(self):
        with self._lock:
            return {
                "status": self._mqtt_status,
                "detail": self._mqtt_detail,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "sensors": dict(self._sensors),
            }


def process_payload(topic, raw_payload):
    if topic not in TOPICS:
        raise ValueError("unsupported MQTT topic")
    if isinstance(raw_payload, bytes):
        raw_payload = raw_payload.decode("utf-8", errors="strict")
    if isinstance(raw_payload, str):
        text = raw_payload.strip()
        if not text:
            raise ValueError("empty MQTT payload")
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            try:
                value = float(text)
            except ValueError as exc:
                raise ValueError("payload is neither valid JSON nor a numeric value") from exc
    else:
        value = raw_payload

    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if isinstance(item, (str, int, float, bool)) or item is None:
                result[str(key)] = item
            elif isinstance(item, list):
                result[str(key)] = item
            else:
                result[str(key)] = str(item)
        if not result:
            raise ValueError("JSON MQTT payload is empty")
        return result
    if isinstance(value, (str, int, float, bool)):
        return {"value": value}
    raise ValueError("unsupported MQTT payload structure")


def create_app(store=None, start_broker=True):
    app = Flask(__name__)
    sensor_store = store or SensorStore()
    app.sensor_store = sensor_store

    @app.route("/")
    def dashboard():
        return render_template_string(DASHBOARD_HTML)

    @app.route("/api/sensors")
    def sensors():
        return jsonify(sensor_store.snapshot())

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    mqtt_client.user_data_set(sensor_store)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            userdata.set_status("connected", "Connected to MQTT broker")
            for topic in TOPICS:
                client.subscribe(topic, qos=0)
        else:
            userdata.set_status("disconnected", f"MQTT connection failed: {reason_code}")

    def on_disconnect(client, userdata, flags, reason_code, properties):
        userdata.set_status("disconnected", "MQTT connection interrupted")

    def on_message(client, userdata, message):
        try:
            payload = process_payload(message.topic, message.payload)
        except (ValueError, UnicodeDecodeError):
            userdata.set_status(userdata._mqtt_status, f"Invalid payload on {message.topic}")
            return
        userdata.update(message.topic, payload)

    mqtt_client.on_connect = on_connect
    mqtt_client.on_disconnect = on_disconnect
    mqtt_client.on_message = on_message

    broker = os.getenv("MQTT_BROKER", "192.168.232.253")
    port = int(os.getenv("MQTT_PORT", "1883"))
    app.mqtt_client = mqtt_client

    def start_mqtt():
        try:
            mqtt_client.connect_async(broker, port, keepalive=60)
            mqtt_client.loop_start()
        except Exception as exc:
            sensor_store.set_status("disconnected", f"MQTT setup error: {exc}")

    if start_broker and not app.config.get("TESTING"):
        start_mqtt()

    return app


DASHBOARD_HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Arduino IoT Dashboard</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }
    main { max-width: 1100px; margin: auto; padding: 24px; }
    h1 { margin-bottom: 6px; }
    #status { display: inline-block; padding: 8px 12px; border-radius: 999px; background: #64748b; }
    #status.connected { background: #15803d; } #status.disconnected { background: #b91c1c; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-top: 24px; }
    .card { background: #1e293b; border-radius: 12px; padding: 18px; min-height: 130px; box-shadow: 0 4px 16px #02061766; }
    .card h2 { font-size: 16px; margin-top: 0; color: #93c5fd; }
    .value { font-size: 28px; font-weight: bold; }
    pre { white-space: pre-wrap; margin: 8px 0 0; color: #cbd5e1; }
  </style>
</head>
<body>
  <main>
    <h1>Arduino UNO R4 WiFi Monitor</h1>
    <div id="status">Connecting...</div>
    <div id="detail"></div>
    <div class="grid" id="cards"></div>
  </main>
  <script>
    const topics = [
      ["arduino/thermo", "Temperature"],
      ["arduino/distance", "Distance"],
      ["arduino/knob", "Knob"],
      ["arduino/movement", "Movement"],
      ["arduino/buttons", "Buttons"]
    ];
    async function refresh() {
      try {
        const response = await fetch("/api/sensors", {cache: "no-store"});
        const data = await response.json();
        const status = document.getElementById("status");
        status.textContent = data.status;
        status.className = data.status;
        document.getElementById("detail").textContent = data.detail;
        const cards = document.getElementById("cards");
        cards.innerHTML = topics.map(([topic, title]) => {
          const value = data.sensors[topic];
          let body = value ? Object.entries(value).map(([k,v]) => `<span class="key">${k}: </span><span class="value">${v}</span>`).join("<br>") : "Waiting for data";
          return `<article class="card"><h2>${title}</h2><div class="value">${body}</div></article>`;
        }).join("");
      } catch (error) {
        document.getElementById("detail").textContent = "Dashboard API temporarily unavailable";
      }
    }
    refresh();
    setInterval(refresh, 1000);
  </script>
</body>
</html>
"""


app = create_app(start_broker=os.getenv("MQTT_DISABLED", "").lower() not in {"1", "true", "yes"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
