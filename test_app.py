import pytest

from app import TOPICS, SensorStore, create_app, process_payload


def test_process_json_payload():
    assert process_payload("arduino/thermo", b'{"temperature":23.5,"unit":"C"}') == {
        "temperature": 23.5,
        "unit": "C",
    }


def test_process_plain_numeric_payload():
    assert process_payload("arduino/distance", "42.5") == {"value": 42.5}


@pytest.mark.parametrize("payload", [b"", b"{bad json}", b"hello"])
def test_invalid_payload_is_rejected(payload):
    with pytest.raises(ValueError):
        process_payload("arduino/thermo", payload)


def test_unsupported_topic_is_rejected():
    with pytest.raises(ValueError, match="unsupported"):
        process_payload("other/topic", "{}")


def test_store_updates_and_retrieves_data():
    store = SensorStore()
    assert store.update("arduino/knob", {"value": 500})
    snapshot = store.snapshot()
    assert snapshot["sensors"]["arduino/knob"] == {"value": 500}
    assert len(snapshot["sensors"]) == len(TOPICS)


def test_store_rejects_unsupported_topic():
    store = SensorStore()
    assert not store.update("other/topic", {"value": 1})


def test_flask_home_and_health_routes():
    app = create_app(start_broker=False)
    app.config["TESTING"] = True
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/health").get_json() == {"status": "ok"}


def test_json_api_response_shape():
    app = create_app(start_broker=False)
    app.config["TESTING"] = True
    response = app.test_client().get("/api/sensors")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data) == {"status", "detail", "updated_at", "sensors"}
    assert set(data["sensors"]) == set(TOPICS)
