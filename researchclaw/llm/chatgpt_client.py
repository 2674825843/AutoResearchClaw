"""ChatGPT plan inference. Never route account tokens via configured proxies."""
import json

import requests

from . import chatgpt_auth as auth
from .client import LLMClient, LLMResponse


class ChatGPTClient(LLMClient):
    def _raw_call(self, model, messages, max_tokens, temperature, json_mode) -> LLMResponse:
        # Plan inference rejects sampling and token-limit parameters.
        inputs = [
            {"role": "developer" if m["role"] == "system" else m["role"],
             "content": m["content"]}
            for m in messages
        ]
        if json_mode:
            inputs.insert(0, {"role": "developer", "content": "Return valid JSON only."})
        body = {"model": model, "input": inputs, "store": False, "stream": True}
        with requests.post(
            auth.API_BASE + "/responses",
            headers={"Authorization": "Bearer " + auth.access_token(),
                     "Accept": "text/event-stream"},
            json=body, stream=True, timeout=(15, self.config.timeout_sec),
            allow_redirects=False,
        ) as response:
            if response.status_code != 200:
                hint = {401: "Sign in again.", 403: "Check model access and consent.",
                        429: "Check ChatGPT usage limits."}.get(response.status_code, "")
                raise RuntimeError(f"ChatGPT HTTP {response.status_code}. {hint}")
            for line in response.iter_lines():
                if not line.startswith(b"data:"):
                    continue
                payload = line[5:].strip()
                if payload == b"[DONE]":
                    break
                event = json.loads(payload)
                kind = event.get("type")
                if kind == "response.completed":
                    result = self._parse_responses_response(event["response"], model)
                    if not result.content.strip():
                        raise RuntimeError("Empty ChatGPT response")
                    return result
                if kind in ("response.failed", "error", "response.incomplete"):
                    raise RuntimeError(f"ChatGPT stream: {kind}")
        raise RuntimeError("ChatGPT stream ended before response.completed")
