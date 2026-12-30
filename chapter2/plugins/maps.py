"""通过官方 MCP 服务查询地点与步行路线；沿用原登记表与循环。"""
import asyncio
import os
from contextlib import asynccontextmanager
from datetime import timedelta
from urllib.parse import quote

# 只接入当前任务需要的只读工具。定义仍从服务端取得。
# 最小权限原则：远程高德 MCP 服务可能提供很多工具，但这里只允许接入 4 个只读工具（文本搜索、地理编码、步行路径规划、地点详情）。
# 动态拉取定义：代码不手写工具描述和参数 Schema，而是启动时从 MCP 服务端动态拉取，保证与服务端一致。
TOOLS = {"maps_text_search", "maps_geo", "maps_direction_walking", "maps_search_detail"}


def register_remote(registry, session, definitions):
    # 记住 MCP 会话所在的异步事件循环 loop。
    loop = asyncio.get_running_loop()

    # 避免循环变量晚绑定：用外层函数 handler(name) 锁住每个工具的 name，防止所有注册的函数最终都调用到循环里的最后一个工具名。
    # registry.add 要求传入一个只收 **arguments 的函数；
    # 但函数内部调 session.call_tool(name, arguments) 又必须知道 name；
    # 所以在invoke上套一层handler锁住name，让invoke知道name
    def handler(name):
        def invoke(**kwargs):
            future = asyncio.run_coroutine_threadsafe(session.call_tool(name, kwargs), loop)
            try:
                result = future.result(timeout=65)
            except TimeoutError:
                future.cancel()
                return {"ok": False, "error": "地图查询超时，请稍后重试。"}

            if result.isError:
                return {"ok": False, "error": "地图服务未完成查询，请检查地点和服务权限。"}
            # 协议成功不代表路线有效；保留业务状态供模型核对
            return {"ok": True, "source": "高德地图MCP",
                    "data": result.structuredContent if result.structuredContent is not None else
                    [item.text for item in result.content if item.type == "text"]}

        return invoke

    found = {tool.name for tool in definitions}
    # 检查 TOOLS 是否为服务端返回工具集合的子集。如果高德侧下线或改名了必需工具，启动时立刻报错
    if not TOOLS <= found:
        raise RuntimeError("地图服务工具清单已变化，请核对接入文档。")
    for tool in definitions:
        if tool.name in TOOLS:
            registry.add(tool.name, tool.description or tool.name, tool.inputSchema, handler(tool.name))


@asynccontextmanager
async def map_service(registry):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    key = os.getenv("AMAP_API_KEY","").strip()
    if not key:
        raise ValueError("请在.env文件中填写 AMAP_API_KEY，申请方式见地图服务配置.md")
    url = "https://mcp.amap.com/mcp?key=" + quote(key, safe="")
    async with streamable_http_client(url) as (reader,writer,_):
        async with ClientSession(reader,writer,read_timeout_seconds=timedelta(seconds=60)) as session:
            await session.initialize()
            definitions = []
            cursor = None
            # 分页拉取工具清单
            while True:
                page = await session.list_tools(cursor=cursor)
                definitions.extend(page.tools)
                cursor=page.nextCursor
                if not cursor:
                    break
            # 把筛选后的工具注册到 registry。
            register_remote(registry,session, definitions)
            # 暂停在此处，进入外部 async with 代码块运行 Agent 主流程；流程结束退出时，自动关闭 ClientSession 和 HTTP 连接。
            yield