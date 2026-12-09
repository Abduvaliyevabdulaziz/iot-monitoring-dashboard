import pytest

import agent


def test_local_ollama_url_is_accepted():
    assert agent.validate_ollama_url("http://127.0.0.1:11434/") == "http://127.0.0.1:11434"


def test_remote_ollama_url_is_rejected():
    with pytest.raises(ValueError, match="local HTTP"):
        agent.validate_ollama_url("https://example.com")


def test_agent_rejects_paths_outside_project():
    with pytest.raises(ValueError, match="Unsafe file path"):
        agent.resolve_edit_path("../outside.py")


def test_agent_rejects_git_directory_edits():
    with pytest.raises(ValueError, match="not allowed"):
        agent.resolve_edit_path(".git/config")


def test_agent_applies_file_content_inside_project(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "ROOT", tmp_path)
    written = agent.apply_files(
        [{"path": "generated.py", "content": "print('local agent')\n"}]
    )
    assert written == [tmp_path / "generated.py"]
    assert written[0].read_text(encoding="utf-8") == "print('local agent')\n"


def test_agent_parses_ollama_file_changes():
    result = agent.parse_model_response(
        '{"summary":"Update app","files":[{"path":"app.py","content":"print(1)"}]}'
    )
    assert result["summary"] == "Update app"
    assert result["files"][0]["path"] == "app.py"


def test_agent_rejects_invalid_ollama_response():
    with pytest.raises(ValueError, match="invalid JSON"):
        agent.parse_model_response("not json")


def test_rag_retrieves_mqtt_document():
    results = agent.retrieve("MQTT Python communication")
    assert results
    assert any("mqtt" in item["title"] for item in results)
