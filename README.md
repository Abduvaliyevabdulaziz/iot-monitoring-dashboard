# Arduino IoT Monitoring Dashboard

Real-time Flask dashboard for MQTT sensor values published by an Arduino UNO R4 WiFi.

## Configuration

The MQTT defaults are:

- Broker: `192.168.232.253`
- Port: `1883`
- Topics: `arduino/thermo`, `arduino/distance`, `arduino/knob`,
  `arduino/movement`, `arduino/buttons`

Override them with `MQTT_BROKER` and `MQTT_PORT`.

## Run locally

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

## Test

```powershell
python -m pytest -v
python -m py_compile app.py agent.py test_app.py
```

The tests do not require an MQTT broker or Arduino.

## Docker

```powershell
docker build -t iot-monitoring-dashboard .
docker run --rm -p 5000:5000 -e MQTT_BROKER=192.168.232.253 iot-monitoring-dashboard
```

## RAG agent

Run `python agent.py` to print the coding-agent configuration. Run
`python -c "import agent; print(agent.retrieve('Flask MQTT thread safety'))"` to rebuild
and demonstrate retrieval from the local knowledge base.

## GitHub publication

Create a GitHub repository, review all generated changes, obtain human approval, and then
publish with:

```powershell
git init
git add .
git commit -m "Add real-time IoT monitoring dashboard"
git branch -M main
git remote add origin <repository-url>
git push -u origin main
```
