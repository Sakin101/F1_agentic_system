import json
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



def run_tools(call):
    argument=call["function"]["arguments"]
    name=call["function"]["name"]
    if TOOL_FUNCTION.get(name) is None:
        return f"Unknown tool. Available:{list(TOOL_FUNCTION)}."
    try:
        result=TOOL_FUNCTION[name]["function"](**argument)
        return json.dumps(result) 
    except TypeError as e:
        return f"Argument error {e} Supported parameters {argument}"



def get_tools():
    return [
        {
                    
            "name": TOOL_FUNCTION["race_winner"]["name"] ,
            "description": TOOL_FUNCTION["race_winner"]["description"],
            "parameters": TOOL_FUNCTION["race_winner"]["parameters"]
        },
                
    ]

