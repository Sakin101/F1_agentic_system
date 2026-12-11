import time
import requests

def get_model_response(config,message,tools):
    
    start_time = time.time()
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

    print(f"**********Time of execution {time.time()-start_time}*************")
    data = resp.json()
    #breakpoint()
    return {
        "message":data["message"],
        "content": data["message"]["content"],
        "tool_call":data["message"]["tool_calls"] if data["message"].get("tool_calls") else [],
        "input_token_count": data["prompt_eval_count"],
        "output_token": data["eval_count"],
    }