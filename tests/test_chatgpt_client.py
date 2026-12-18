from unittest.mock import MagicMock

import pytest

from researchclaw.config import RCConfig
from researchclaw.llm import create_llm_client
from researchclaw.llm import chatgpt_client as plan


@pytest.fixture
def client(monkeypatch):
    from researchclaw.chatgpt import configure
    import shutil
    from pathlib import Path
    import tempfile

    with tempfile.TemporaryDirectory() as tmp, monkeypatch.context() as patch:
        shutil.copy(Path(__file__).parents[1] / "config.researchclaw.example.yaml", tmp)
        patch.chdir(tmp)
        configure("test-model")
        config = RCConfig.load("config.chatgpt.yaml")
        yield create_llm_client(config)


def test_stream(client, monkeypatch):
    monkeypatch.setattr(plan.auth, "access_token", lambda: "fake")
    post = MagicMock()
    monkeypatch.setattr(plan.requests, "post", post)
    response = post.return_value.__enter__.return_value
    response.status_code = 200
    response.iter_lines.return_value = [
        b'event: response.completed',
        b'data: {"type":"response.completed","response":{"model":"selected",'
        b'"output":[{"type":"message","content":[{"type":"output_text","text":"OK"}]}],'
        b'"usage":{"input_tokens":3,"output_tokens":2}}}',
    ]
    result = client.chat([{"role":"user","content":"check"}], system="policy", json_mode=True)
    assert (result.content, result.model, result.total_tokens) == ("OK", "selected", 5)
    assert post.call_args.args == ("https://api.openai.com/v1/responses",)
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer fake"
    assert not kwargs["allow_redirects"]
    body = kwargs["json"]
    assert not body["store"] and body["stream"]
    assert set(body) == {"store", "stream", "model", "input"}
    assert body["input"][1]["role"] == "developer"
    response.iter_lines.return_value = [b'data: [DONE]']
    with pytest.raises(RuntimeError, match="before response.completed"):
        client.chat([{"role":"user","content":"check"}])


def test_signed_out(client, monkeypatch, tmp_path):
    monkeypatch.setattr(plan.auth, "AUTH_FILE", tmp_path / "missing")
    ok, detail = client.preflight()
    assert not ok and "chatgpt login" in detail
