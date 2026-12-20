import json


def agent_loop(messages, model, run_tool, max_calls=12):
    for _ in range(max_calls):
        reply = model(messages)
        messages.append(reply)
        calls = reply.get("tool_calls",[])
        if not calls:
            return reply.get("content","")
        for call in calls:
            result = run_tool(call )
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    raise RuntimeError("已经达到最大调用次数")
