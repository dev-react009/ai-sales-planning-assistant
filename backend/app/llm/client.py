import json
import re

MODEL_NAME = "@cf/openai/gpt-oss-120b"


def _to_py(obj):
    return obj.to_py() if hasattr(obj, "to_py") else obj


def _extract_ai_text(res) -> str:
    data = _to_py(res)
    if isinstance(data, str):
        return data
    if not isinstance(data, dict):
        return str(data or "")

    # OpenAI Responses API format (used by @cf/openai/gpt-oss-120b on Workers AI)
    if isinstance(data.get("output_text"), str):
        return data["output_text"]

    output = data.get("output")
    if isinstance(output, list):
        parts: list[str] = []
        for item in output:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "message":
                for block in item.get("content", []):
                    if isinstance(block, dict) and isinstance(block.get("text"), str):
                        parts.append(block["text"])
        if parts:
            return "".join(parts)

    # Standard Workers AI text-generation / OpenAI chat-completions fallbacks
    if isinstance(data.get("response"), str):
        return data["response"]

    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        msg = choices[0].get("message", {})
        if isinstance(msg, dict) and isinstance(msg.get("content"), str):
            return msg["content"]

    return ""


async def generate_answer(env, prompt: str) -> str:
    res = await env.AI.run(
        MODEL_NAME,
        {
            "input": prompt,
        },
    )
    return _extract_ai_text(res).strip()


async def generate_json(env, prompt: str) -> dict:
    raw = await generate_answer(env, prompt)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    json_str = match.group(0) if match else (cleaned or "{}")
    return json.loads(json_str)
