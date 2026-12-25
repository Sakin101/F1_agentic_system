from dataclasses import dataclass,field,asdict
from typing import Literal
import json
from pathlib import Path

@dataclass
class ToolCallRecord:
    name:str
    arguments:dict
    result:str
    error_type:str|None

@dataclass
class TraceStep:
    index:int
    content:str
    thinking:str | None
    tool_calls: list[ToolCallRecord]
    text_tool_call:bool
    input_tokens:int
    output_tokens: int
    duration_s: float

@dataclass
class RunTrace:
    run_id:str
    question_id:str | None
    question: str
    config: dict
    system_prompt: str
    tool_names: list[str]
    started_at: str
    steps: list[TraceStep]=field(default_factory=list)
    final_answer: str | None=None
    stop_reason: Literal["answered", "step_cap", "error"] | None = None
    error: str | None=None

def append_trace(trace: RunTrace, path:Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf=8") as f:
        f.write(json.dumps(asdict(trace),ensure_ascii=False)+"\n")
