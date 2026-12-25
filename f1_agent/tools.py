import json
from dataclasses import dataclass
from f1_agent.errors import F1DataError
from pydantic import BaseModel, ConfigDict, ValidationError, Field
from f1_agent.data_loader import DataLoader
from f1_agent.errors import DataUnavailable, F1DataError

_loader=DataLoader()



@dataclass
class ToolResult:
    text:str
    error_type:str | None

class RaceWinnerArgs(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    year:int = Field(ge=1950,description="Season year, e.g. 2023")
    race:str = Field(description="Race name, circuit, city or country, e.g. 'Monza' or 'Italian Grand Prix'")

def race_winner(year,race):
    info=_loader.find_session(year,race,"R")
    results=_loader.load_tables(info)["results"]
    winner=results[results["position"]==1]
    if winner.empty:
        raise DataUnavailable(f"No winner recorded for the {year} {info.event_name}")
    row=winner.iloc[0]
    return{
        "year": info.year,
        "round": info.round,
        "race": info.event_name,
        "winner": row["driver_name"],
        "driver_code": row["driver_code"],
        "team": row["team"],
    }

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
        return ToolResult(f"Error: unknown tool {name!r}. Available: {list(TOOL_FUNCTION)}","unknown_tool")
    try:
        args=tool["args"].model_validate(arguments)
    except ValidationError as e:
        problems = "; ".join(
            f"{'.'.join(map(str, err['loc'])) or 'arguments'}: {err['msg']}" for err in e.errors()
        )
        return ToolResult(f"Error: invalid arguments for {name}: {problems}. Fix them and call {name} again.", "invalid_arguments")
    try:
        result = tool["function"](**args.model_dump())
    except F1DataError as e:
        return ToolResult(f"Error: {e}", type(e).__name__)
    # except ValueError as e:
    #     return ToolResult(f"Error :{e}", True)
    return ToolResult(json.dumps(result), None)

def get_tools():
    return [
        {"name":name,"description":t["description"],"parameters":t["args"].model_json_schema()}for name,t in TOOL_FUNCTION.items()       
    ]

