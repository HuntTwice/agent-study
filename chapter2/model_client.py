import json
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    # 不把携带密钥的请求转发到服务返回的其他地址。
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def call_model(messages, config, tools):
    payload = {
        "model": config["LLM_MODEL_ID"], "messages": messages,
        "tools": tools, "tool_choice": "auto", "stream": False,
    }
    request = Request(
        config["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + config["LLM_API_KEY"],
                 "Content-Type": "application/json"},
    )
    print("正在调用模型……")
    try:
        with build_opener(NoRedirect).open(request, timeout=45) as response:
            data = json.load(response)
            choice = data["choices"][0]
    except HTTPError as exc:
        raise RuntimeError(f"模型接口返回 HTTP {exc.code}，请检查服务配置与额度。") from None
    except URLError:
        raise RuntimeError("模型连接失败，请检查接口地址与网络。") from None
    # 被截断或被服务拒绝的输出不能当作正常完成。
    if choice.get("finish_reason") not in ("stop", "tool_calls"):
        raise RuntimeError("模型输出未正常结束，请检查服务返回。")
    return choice["message"],data.get("usage")
