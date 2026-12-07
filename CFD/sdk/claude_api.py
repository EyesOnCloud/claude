"""One function to call Claude through the Anthropic API (uses ANTHROPIC_API_KEY)."""

import os
import anthropic

MODEL_ID = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

client = anthropic.Anthropic()


def call_claude(system, messages, tools=None, max_tokens=2048):
    kwargs = dict(
        model=MODEL_ID,
        max_tokens=max_tokens,
        system=system,
        messages=messages
    )

    if tools:
        kwargs["tools"] = tools

    resp = client.messages.create(**kwargs)

    return {
        "stop_reason": resp.stop_reason,
        "content": [
            b.model_dump(exclude_none=True)
            for b in resp.content
        ]
    }


if __name__ == "__main__":
    print(f"model={MODEL_ID}")

    r = call_claude(
        "Reply with exactly: API_OK",
        [{"role": "user", "content": "ping"}],
        max_tokens=1024
    )

    text = "\n".join(
        block["text"]
        for block in r["content"]
        if block["type"] == "text"
    )

    print(r["stop_reason"], "|", text)
