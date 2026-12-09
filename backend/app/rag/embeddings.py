MODEL_NAME = "@cf/baai/bge-base-en-v1.5"


def _to_py(obj):
    return obj.to_py() if hasattr(obj, "to_py") else obj


async def create_embedding(env, text: str) -> list[float]:
    res = _to_py(await env.AI.run(MODEL_NAME, {"text": [text]}))
    return [float(x) for x in res["data"][0]]
