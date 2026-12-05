import requests
import json
import time

def race_winner(year,race):
    return {"winner":"Max Verstappen","race":f"{year} {race}"}

TOOL_FUNCTION = {
    "race_winner": {"function":race_winner,
                    "name":"race_winner",
                    "description":"Only for finding who won the specific race. Not for defination"
                    ,"parameters": {
                            "type": "object",
                            "properties": {
                                "year": {"type": "integer"},
                                "race": {"type": "string"},
                            },
                        
                        "required": ["year", "race"], 
                    }}
}

def get_model_response(message, tools):

    start_time = time.time()
    resp = requests.post(
        url="http://localhost:11434/api/chat",
        json={
            "model": "llama3.1:8b",
            "tools":tools,
            "messages": message,
            "stream": False,
            "options": {"num_ctx": 8192, "temperature": 0},
        },
        timeout=120,
        
    )
    print(f"**********Time of execution {time.time()-start_time}*************")
    data = resp.json()
    return {
        "message":data["message"],
        "content": data["message"]["content"],
        "tool_call":data["message"]["tool_calls"] if data["message"].get("tool_calls") else [],
        "input_token_count": data["prompt_eval_count"],
        "output_token": data["eval_count"],
    }


def run_agent_loop(message,tools):
    
    for i in range(3):
        print("**Mesage inside loop***")
        print(message)
        print("**Mesage inside loop***")
        direct_response = get_model_response(message=message,tools=tools)
        print(f"******Direct response :{direct_response}***********")
        message.append({"role":"assistant","content":direct_response["content"],"tool_calls":direct_response["tool_call"]})
        if not direct_response.get("tool_call"):
            print(direct_response["content"])
            print(f"Scuucessful response token count : {direct_response["output_token"]}")
            break
        for call in direct_response.get("tool_call"):
            fn=TOOL_FUNCTION.get(call["function"]["name"])
            if fn is None:           
                message.append({"role":"tool",
                       "content":f"Unknown tool. Available:{list(TOOL_FUNCTION)}."})       
            else:
                try:
                    result=fn["function"](**call["function"]["arguments"])
                    message.append({"role":"tool","content":json.dumps(result)})
                    print(f"Successful function call token_count {direct_response["output_token"]}")
                    break
                except TypeError as e:
                    message.append({"role":"tool",
                                       "content":f"Argument error {e} Supported parameters {fn["parameters"]}"})
message=[{"role":"system",
          "content":"Use tool call only for data. Answer general F1 questions directly"
          }]

prompt="Who is the winner of italian grand prix 2021?"


message.append({
    "role":"user",
    "content":prompt})
tools=[
                {
                    "type": "function",
                    "function": {
                        "name": TOOL_FUNCTION["race_winner"]["name"] ,
                        "description": TOOL_FUNCTION["race_winner"]["description"],
                        "parameters": TOOL_FUNCTION["race_winner"]["parameters"]},
                }
            ]
run_agent_loop(message=message,tools=tools)

prompt="What is drs?"
message=[{"role":"system",
          "content":"Use tool call only for data. Answer general F1 questions directly"
          }]
message.append({
    "role":"user",
    "content":prompt
})
tools=[
                {
                    "type": "function",
                    "function": {
                        "name": TOOL_FUNCTION["race_winner"]["name"] ,
                        "description": TOOL_FUNCTION["race_winner"]["description"],
                        "parameters": TOOL_FUNCTION["race_winner"]["parameters"]},
                }
            ]
print("*******DRS test**************")
print(message)
run_agent_loop(message=message,tools=tools)