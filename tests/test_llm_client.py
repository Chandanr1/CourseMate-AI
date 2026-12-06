"""Check the real ChatOpenAI adapter against a simulated HTTP transport."""

import json
from functools import partial

import httpx
from langchain_openai import ChatOpenAI

from config.settings import Settings
from src.citations import make_evidence
from src.llm_client import OpenAIProvider
from src.rag_pipeline import answer_question


def test_adapter_sends_json_without_tools(monkeypatch, chunk):
    requests = []

    def fake_endpoint(request):
        requests.append(json.loads(request.content))
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(200, json={
            "id": "chatcmpl-mock", "object": "chat.completion", "created": 0, "model": "gpt-4.1-mini",
            "choices": [{
                "index": 0, "finish_reason": "stop",
                "message": {"role": "assistant", "content": '{"status":"insufficient","claims":[]}'},
            }],
        })

    with httpx.Client(transport=httpx.MockTransport(fake_endpoint)) as client:
        monkeypatch.setattr("src.llm_client.ChatOpenAI", partial(ChatOpenAI, http_client=client))
        settings = Settings(api_key="test-only-placeholder")
        provider = OpenAIProvider(settings)
        evidence = make_evidence([chunk("An index organizes keys.")])
        result = answer_question(provider, "How does TCP start?", [], evidence)
    assert result.status == "insufficient"
    request, = requests
    assert request["response_format"] == {"type": "json_object"}
    assert "tools" not in request
    assert request["messages"][0]["role"] == "system"
    assert "An index organizes keys." in request["messages"][1]["content"]
    assert "notes.pdf" not in request["messages"][1]["content"]
