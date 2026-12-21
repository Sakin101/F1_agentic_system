from config import Config
import argparse
from f1_agent.agent import run_agent_loop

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
    args = parser.parse_args()
    config = Config(
        model_name=args.model_name,
        max_run=args.max_run,
        num_ctx=args.num_ctx,
        thinking=args.thinking,
        temperature=args.temperature,
    )
    breakpoint()
    message = [
        {
            "role": "system",
            "content": "Use tool call only for data. Answer general F1 questions directly",
        }
    ]
    prompt = "Who is the winner of italian grand prix 2024?"
    message.append({"role": "user", "content": prompt})
    run_agent_loop(config=config, message=message)
    prompt = "What is drs?"
    message = [
        {
            "role": "system",
            "content": "Use tool call only for data. Answer general F1 questions directly",
        }
    ]
    message.append({"role": "user", "content": prompt})
    
    run_agent_loop(config=config, message=message)
