import time
import requests
from dataclasses import dataclass

@dataclass
class ModelReply:
    message:dict
    content:str
    thinking:str | None
    tool_calls: list[dict]
    input_tokens: int
    output_tokens: int
    duration_s:float
    

def get_model_response(config,message,tools):
    
    start_time = time.perf_counter()
    try:
        resp = requests.post(
        url="http://localhost:11434/api/chat",
        json={
            "model": config.model_name,
            "tools":tools,
            "messages": message,
            "stream": False,
            "think":config.thinking,
            "options": {"num_ctx": config.num_ctx, "temperature": config.temperature},
        },
        timeout=120,
        
        )
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(
            "Error: Could not connect to Ollama. "
            "Is the Ollama server running?"
        ) from e

    except requests.exceptions.Timeout as e:
        raise RuntimeError(
            "Error: Ollama request timed out after 120 seconds."
        ) from e

    duration=time.perf_counter()-start_time
    if resp.status_code!=200 or "error" in data:
            raise RuntimeError(f"Ollama error: {data.get('error', resp.text)}")
    data = resp.json()
    msg= data["message"]
    #breakpoint()
    return ModelReply(
        message=msg,
        content=msg.get("content",""),
        thinking=msg.get("thinking"),
        tool_calls=msg.get("tool_calls") or [],
        input_tokens=data.get("prompt_eval_count",0),
        output_tokens=data.get("eval_count",0),
        duration_s=duration
    )