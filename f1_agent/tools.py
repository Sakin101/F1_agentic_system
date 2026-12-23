import json
from dataclasses import dataclass
from f1_agent.errors import F1DataError

@dataclass
class ToolResult:
    text:str
    is_error:bool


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

def run_tools(call: dict) -> ToolResult:
    name = call["function"]["name"]
    arguments = call["function"]["arguments"]
    tool = TOOL_FUNCTION.get(name)
    if tool is None:
        return ToolResult(f"Error: unknown tool {name!r}. Available: {list(TOOL_FUNCTION)}", True)
    try:
        result = tool["function"](**arguments)
    except TypeError as e:
        expected = list(tool["parameters"]["properties"])
        return ToolResult(f"Error: bad arguments for {name}: {e}. Expected parameters: {expected}", True)
    except F1DataError as e:
        return ToolResult(f"Error: {e}", True)
    # except ValueError as e:
    #     return ToolResult(f"Error :{e}", True)
    return ToolResult(json.dumps(result), False)
1
def get_tools():
    return [
        {
            "name": TOOL_FUNCTION["race_winner"]["name"] ,
            "description": TOOL_FUNCTION["race_winner"]["description"],
            "parameters": TOOL_FUNCTION["race_winner"]["parameters"]
        },
                
    ]

