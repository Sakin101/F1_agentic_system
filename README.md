# F1 analysis agent (local LLMs)

An agent that answers questions about Formula 1 by calling data tools. It runs on local
models through Ollama. The agent loop is written by hand, with no framework, so every
step can be seen and measured. Goal: compare `llama3.1:8b` and `qwen3.5:9b` on the
same harness.

## What's here
| Layer | File | What it does |
|---|---|---|
| Config | `config.py` | Frozen `Config`: model name, step cap (`max_run`), `num_ctx`, thinking, temperature. Checked on creation. The model is config, never hard-coded. |
| LLM adapter | `f1_agent/llm.py` | One Ollama chat call that returns a `ModelReply` (content, thinking, tool calls, token counts, duration). |
| Agent loop | `f1_agent/agent.py` | Tool-calling loop with a step cap. Ends as `answered`, `step_cap` or `error`. |
| Tool registry | `f1_agent/tools.py` | Tools with Pydantic argument models (strict types, no extra fields). `run_tools` returns a `ToolResult` (`text`, `is_error`). Unknown tools, bad arguments and F1 data errors go back to the model as error text. |
| Errors | `f1_agent/errors.py` | `F1DataError` family: RaceNotFound, SessionNotHeld, DataUnavailable, AmbiguousRace, UnSupportedSession. |
| Trace | `f1_agent/trace.py` | `RunTrace` → `TraceStep` → `ToolCallRecord`, appended to a JSONL file. |
| Batch runner | `main.py` | Runs every question in the eval set. One failing question never stops the batch. Writes `runs/{timestamp}_{model}.jsonl`. |
| Data loader | `f1_agent/data_loader.py`, `f1_agent/jolpica.py` | Jolpica (Ergast-style) data mapped into our own tables (results, laps, session_info), cached as Parquet. Not yet connected to the tools. |
| Eval set | `eval_set/eval.jsonl` | 4 questions, each with the tool calls we expect (an empty list = answer directly). |

## Tools
- `race_winner(year, race)`: **a stub for now** that always returns "Max Verstappen". It is used to study
  how the model behaves with tools, not to give correct answers.

## Run
Needs Ollama running locally, with the model pulled.

    python main.py --model_name llama3.1:8b --max_run 5
    # optional: --num_ctx 8192 --thinking --temperature 0.0
    #           --question eval_set/eval.jsonl --out_dir runs

## Next
- Connect `race_winner` to the data loader.
- Add tools one at a time and re-test tool selection after each one.
- Grow the eval set and add an offline scoring script.