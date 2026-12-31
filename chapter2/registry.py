import json

from jsonschema import Draft202012Validator, ValidationError


class ToolRegistry:
    def __init__(self, max_tools=16):
        self.tools = {}
        self.call_count = 0
        self.max_tools = max_tools
        self.events = []
        self.visible = None #None表示提供全部，集合表示本轮已加载的工具

    def add(self, name, description, parameters, handler):
        if name in self.tools:
            raise ValueError(f"工具重复注册:{name}")
        Draft202012Validator.check_schema(parameters)
        self.tools[name] = (description, parameters, handler)

    def definitions(self):
        return [{"type": "function", "function": {
            "name": name,
            "description": description,
            "parameters": scheme
        }} for name, (description, scheme, _) in self.tools.items() if self.visible is None or name in self.visible]

    def execute(self, call):
        # 超出总预算时停止循环，不会执行后面的工具
        if self.call_count >= self.max_tools:
            raise RuntimeError("已达到调用上限")
        self.call_count += 1
        name = "<invalid>"
        try:
            request = call["function"]
            name = request["name"]
            arguments = json.loads(request["arguments"])
            if self.visible is not None and name not in self.visible:
                raise ValueError("工具尚未加载")
            _, scheme, handler = self.tools[name]
            Draft202012Validator(scheme).validate(arguments)
            result = handler(**arguments)
        except (KeyError, TypeError, ValueError, ValidationError):
            result = {"ok": False, "error": "工具名称、参数或目标无效；请按工具说明修正。"}
        except Exception:
            result = {"ok": False, "error": "工具执行失败，请检查连接或回读当前结果。"}
        self.events.append({"tool": name, "result": result})
        print(f"  {name}:{'失败' if result.get("ok") is False else '完成'}")
        return json.dumps(result, ensure_ascii=False)


def object_schema(**properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


TEXT = {"type": "string", "minLength": 1}
