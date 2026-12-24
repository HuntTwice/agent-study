from chapter2.plan_tools import register_plan_tools
from travel_tools import read_document, search_web

from registry import ToolRegistry, object_schema, TEXT
from loop import agent_loop
from model_client import call_model
def create_registry(search_client,output):
    registry = ToolRegistry(max_tools=16)
    search_count = 0

    def search(query):
        nonlocal search_count
        if search_count >= 4:
            return {"ok": False, "error": "搜索次数已用尽，请根据已有结果回答"}
        search_count += 1
        return search_web(search_client, query)

    registry.add("read_document", "读取资料目录内的UTF-8文本文件，返回文件名和正文。",
                 object_schema(name=TEXT), read_document)
    registry.add("search_web", "搜索网页，返回标题、链接和摘要。",
                 object_schema(query={**TEXT, "maxLength": 200}), search)
    register_plan_tools(registry,output)
    return registry


def run_agent(messages, config, search_client,output):
    registry = create_registry(search_client,output)

    def model(current):
        return call_model(current, config, registry.definitions())

    return agent_loop(messages, model, registry.execute,max_calls=10)
