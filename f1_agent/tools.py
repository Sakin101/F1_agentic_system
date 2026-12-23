import json
from dataclasses import dataclass
from f1_agent.errors import F1DataError
from pydantic import BaseModel, ConfigDict, ValidationError


@dataclass
class ToolResult:
    text:str
    is_error:bool

class RaceWinnerArgs(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    year:int
    race:str

def race_winner(year,race):
    return {"winner":"Max Verstappen","race":f"{year} {race}"}

TOOL_FUNCTION = {
    "race_winner": {"function":race_winner,
                    "description":"Only for finding who won the specific race."
                    ,"args":RaceWinnerArgs}
}

def run_tools(call: dict) -> ToolResult:
    name = call["function"]["name"]
    arguments = call["function"]["arguments"]
    tool = TOOL_FUNCTION.get(name)
    if tool is None:
        return ToolResult(f"Error: unknown tool {name!r}. Available: {list(TOOL_FUNCTION)}", True)
    try:
        args=tool["args"].model_validate(arguments)
    except ValidationError as e:
        problems = "; ".join(
            f"{'.'.join(map(str, err['loc'])) or 'arguments'}: {err['msg']}" for err in e.errors()
        )
        return ToolResult(f"Error: invalid arguments for {name}: {problems}. Fix them and call {name} again.", True)
    try:
        result = tool["function"](**args.model_dump())
    except F1DataError as e:
        return ToolResult(f"Error: {e}", True)
    # except ValueError as e:
    #     return ToolResult(f"Error :{e}", True)
    return ToolResult(json.dumps(result), False)

def get_tools():
    return [
        {"name":name,"description":t["description"],"parameters":t["args"].model_json_schema()}for name,t in TOOL_FUNCTION.items()       
    ]

