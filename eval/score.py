import argparse
import csv
import json
from collections import Counter
from pathlib import Path

MODEL_ARG_ERROR={"invalid_arguments","unknown_tool"}

def load_jsonl(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def all_call(trace):
    #breakpoint()
    return [call for step in trace["steps"] for call in step["tool_calls"]]

def first_call_ok(trace:dict,expected:list[dict]):
    if not trace["steps"]:
        return None
    first = trace["steps"][0]
    if first["text_tool_call"]:
        return False
    return {c["name"] for c in first["tool_calls"]}=={e["name"] for e in expected} 

def expected_met(calls,expected,check):
    if not expected:
        return None
    return all(any(check(call,exp) for call in calls) for exp in expected)
def norm(value):
    return value.strip().lower() if isinstance(value, str) else value

def raw_args_ok(call: dict, exp: dict) -> bool:
    args = call["arguments"] if isinstance(call["arguments"], dict) else {}
    return call["name"] == exp["name"] and all(
        norm(args.get(key)) == norm(value) for key, value in exp["arguments"].items()
    )

def resolved_ok(call,exp):
    if call["name"] != exp["name"] or call["error_type"] is not None:
        return False
    result=json.loads(call["result"])
    return all(result.get(key) == value for key, value in exp["match"].items())    


def score(trace:dict, question:dict):
    excepted= question["ground_tool_calls"]
    calls=all_call(trace)
    error_type=Counter(call["error_type"] for call in calls)
    #breakpoint()
    return {
        "question_id":trace["question_id"],
        "model":trace["config"]["model_name"],
        "thinking":trace["config"]["thinking"],
        "mapping_type":question.get("mapping_type"),
        "stop_reason":trace["stop_reason"],
        "n_steps": len(trace["steps"]),
        "first_call_ok":first_call_ok(trace,excepted),
        "n_calls": len(calls),
        "extra_calls":max(0,len(calls)-len(excepted)),
        "n_invalid_args": sum(error_type[e] for e in MODEL_ARG_ERROR),
        "args_raw_ok":expected_met(calls,excepted,raw_args_ok),
        "args_resolved_ok":expected_met(calls,excepted,resolved_ok),
        "text_tool_call": any(step["text_tool_call"] for step in trace["steps"])
    }
def main():
    parser=argparse.ArgumentParser(description="Scorer a run fule with code checks")
    parser.add_argument("run_file",type=Path)
    parser.add_argument("--eval",type=Path,default=Path("eval_set/eval.jsonl"))
    parser.add_argument("--out_dir",type=Path, default=Path("scores"))
    args=parser.parse_args()
    #breakpoint()
    questions={str(q["id"]):q for q in load_jsonl(args.eval)}
    #breakpoint()
    rows = [score(trace, questions[trace["question_id"]]) for trace in load_jsonl(args.run_file)]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / f"{args.run_file.stem}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}")


if __name__=="__main__":
    main()