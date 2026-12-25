import uuid
import traceback
from dataclasses import asdict
from datetime import datetime, timezone
from f1_agent.llm import get_model_response
from f1_agent.tools import get_tools, run_tools
from f1_agent.trace import RunTrace, TraceStep, ToolCallRecord

SYSTEM_PROMPT = "Use tool call only for data. Answer general F1 questions directly."


def run_agent_loop(config, question: str, question_id: str | None = None):
    tools_infos = get_tools()
    tools = [
        {
            "type": "function",
            "function": {
                "name": tool_info["name"],
                "description": tool_info["description"],
                "parameters": tool_info["parameters"],
            },
        }
        for tool_info in tools_infos
    ]
    message = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    trace = RunTrace(
        run_id=uuid.uuid4().hex,
        question_id=question_id,
        question=question,
        config=asdict(config),
        system_prompt=SYSTEM_PROMPT,
        tool_names=[t["name"] for t in tools_infos],
        started_at=datetime.now(timezone.utc).isoformat(),
    )
    for i in range(config.max_run):
        try:
            direct_response = get_model_response(
                config=config, message=message, tools=tools
            )
        except RuntimeError as e:
            trace.stop_reason = "error"
            trace.error = str(e)
            return trace

        message.append(direct_response.message)
        step = TraceStep(
            index=i,
            content=direct_response.content,
            thinking=direct_response.thinking,
            tool_calls=[],
            text_tool_call=False,
            input_tokens=direct_response.input_tokens,
            output_tokens=direct_response.output_tokens,
            duration_s=direct_response.duration_s
        )
        trace.steps.append(step)
        if not direct_response.tool_calls:
            trace.final_answer,trace.stop_reason=direct_response.content,"answered"
            return trace
        for call in direct_response.tool_calls:
            try:
                result = run_tools(call)
            except Exception as e:
                step.tool_calls.append(ToolCallRecord(
                    name=call["function"]["name"],
                    arguments=call["function"]["arguments"],
                    result="",
                    error_type="harness_bug",
                ))
                trace.stop_reason = "error"
                trace.error = traceback.format_exc()
                return trace
            message.append({"role": "tool", "content": result.text})
            step.tool_calls.append(ToolCallRecord(
                name=call["function"]["name"],
                arguments=call["function"]["arguments"],
                result=result.text,
                error_type=result.error_type
            ))
        
    trace.stop_reason="step_cap"
    return trace
