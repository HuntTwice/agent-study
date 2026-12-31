def register_discovery(registry):
    def discover_tools(names=None):
        if not names:
            return {"ok": True,
                    "catalog": [{"name": name, "description": definition[0]} for name, definition in
                                registry.tools.items() if name != "discover_tools"]}

        if any(name not in registry.tools for name in names):
            return {"ok": False, "error": "unknown_tool", "hint": "先查询目录，在选择其中的工具。"}
        registry.visible.update(names)
        return {"ok": True,
                "definition": [item for item in registry.definitions() if item["function"]["name"] in names]}

    scheme = {"type": "object", "properties": {
        "names": {"type": "array", "items": {"type": "string"}, "maxItems": 8, "uniqueItems": True}
    }, "required": [], "additionalProperties": False}
    registry.add("discover_tools","不传 names 时查看工具目录；传入工具名称列表时加载完整定义，随后再调用。",
                 scheme,discover_tools)
    registry.visible = {"discover_tools"}
    return "工具按需加载，先调用 discover_tools 查看目录，再加载所需工具的定义：未加载的工具不能执行。"
