from config import Config
import traceback
import argparse
from collections import Counter
from dataclasses import asdict
from f1_agent.agent import run_agent_loop
from pathlib import Path
import json
from f1_agent.trace import RunTrace,append_trace
import uuid
from datetime import datetime, timezone


def load_questions(path: Path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def run_batch(config, questions: list[dict],out_path:Path):
    couts=Counter()
    for q in questions:
        qid=str(q["id"])
        try:
            trace=run_agent_loop(config=config,question=q["question"],question_id=qid)
        except Exception:
            trace=RunTrace(
                run_id=uuid.uuid4().hex, question_id=qid,question=q["question"],
                config=asdict(config),system_prompt="",tool_names=[],started_at=datetime.now(timezone.utc).isoformat(),
                stop_reason="error", error=traceback.format_exc()
            )
        append_trace(trace,out_path)
        couts[trace.stop_reason]+=1
        print(f"[{qid}] {trace.stop_reason}")
    return couts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run model configuration")
    parser.add_argument(
        "--model_name", type=str, required=True, help="Name of the model"
    )
    parser.add_argument(
        "--max_run", type=int, required=True, help="Maximum number of runs"
    )
    parser.add_argument(
        "--num_ctx", type=int, default=8192, help="Context window size (default: 8192)"
    )
    parser.add_argument(
        "--thinking", action="store_true", help="Enable thinking mode (default: False)"
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature (default: 0.0)",
    )
    parser.add_argument("--question",default="eval_set/eval.jsonl")
    parser.add_argument("--out_dir",default="runs")
    args = parser.parse_args()
    config = Config(
        model_name=args.model_name,
        max_run=args.max_run,
        num_ctx=args.num_ctx,
        thinking=args.thinking,
        temperature=args.temperature,
    )
    questions=load_questions(Path(args.question))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    batch_id = f"{stamp}_{config.model_name.replace(':', '-')}"
    counts = run_batch(config, questions, Path(args.out_dir) / f"{batch_id}.jsonl")
    print(dict(counts))   