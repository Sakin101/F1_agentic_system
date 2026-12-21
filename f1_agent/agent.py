
import json
from f1_agent.llm import get_model_response
from f1_agent.tools import get_tools,run_tools


def run_agent_loop(config,message):
    tools_infos=get_tools()
    tools=[
        {
            "type":"function",
            "function":{
                "name": tool_info["name"] ,
                "description": tool_info["description"],
                        "parameters": tool_info["parameters"]}
            }
        for tool_info in tools_infos

    ]

    for i in range(config.max_run):
        direct_response = get_model_response(config=config,message=message,tools=tools)
        #print(f"******Direct response :{direct_response}***********")
        message.append({"role":"assistant","content":direct_response["content"],"tool_calls":direct_response["tool_call"]})
        if not direct_response.get("tool_call"):
            #print(direct_response["content"])
            #print(f"Scuucessful response token count : {direct_response["output_token"]}")
            break
        for call in direct_response.get("tool_call"):
            result= run_tools(call)
            message.append({"role":"tool","content":result})