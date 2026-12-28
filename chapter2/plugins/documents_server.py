
from pathlib import Path
import sys
from typing import Any
# 把 chapter2 目录加到 Python 查找模块的路径最前面，这样后面才能 import travel_tools。
# 1. **`__file__`** Python 内置变量，表示当前脚本自己的文件路径： `...\chapter2\plugins\documents_server.py`
# 2. **`Path(__file__)`** 把路径字符串转成 `pathlib.Path` 路径对象，方便后续取父目录。
# 3. **`.resolve()`** 把它解析成标准的**绝对路径**（消除相对路径 `.\`、`..\` 或软链接的影响），确保不管从哪个目录启动脚本，结果都一致： `F:\project\PythonProject\agent-study\chapter2\plugins\documents_server.py`
# 4. **`.parents[1]`** `.parents` 会按“从近到远”列出所有祖先目录（下标从 `0` 开始）：
#    - `parents[0]` → 上一级目录：`...\chapter2\plugins`
#    - `parents[1]` → 上两级目录：`...\chapter2`（正好是 `travel_tools.py` 所在的目录）
# 5. **`str(...)`** 把 `Path` 对象转回普通字符串（因为 `sys.path` 要求元素是字符串）。
# 6. **`sys.path.insert(0, ...)`** `sys.path` 是一个列表，存放着 Python 执行 `import` 时会去查找的目录。`insert(0, ...)` 把 `...\chapter2` 插到列表**最前面（索引 0）**，让 Python 优先在这个目录里寻找模块。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp.server.fastmcp import FastMCP


from travel_tools import read_document as read_local_document

# 使用 FastMCP("旅行资料") 初始化一个名为 "旅行资料" 的 MCP 服务器对象
server = FastMCP("旅行资料")

# 通过 @server.tool() 装饰器，把 read_document(name: str) -> dict 注册为一个可供 AI 调用的工具：
# 工具的说明（docstring）和参数类型注解会被 MCP 自动转成工具 schema，告诉模型“这个工具能按相对路径读取旅行资料”。
# 实际执行时委托给 read_local_document(name)

@server.tool()
def read_document(name:str)->dict:
    """按相对目录读取允许访问的旅行资料。"""
    return read_local_document(name)



if __name__ == '__main__':
    # 以 stdio 方式启动服务,直接运行此脚本时，调用 server.run(transport="stdio")，通过标准输入/输出与 MCP 客户端（如 Agent 主程序）通信。
    server.run(transport="stdio")