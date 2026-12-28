"""MCP 会话留在异步线程；同步行动循环通过桥接函数调用工具。"""
import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
import sys


@asynccontextmanager
async def document_service(registry):
    # from 写到函数里面，只有在执行这个函数的时候才会导入，如果缺少依赖，
    # 只有执行函数的时候会报错，加载这个文件的时候不会报错
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    # 创建MCP服务端启动配置
    # command指定启动命令 sys.executable 指定当前程序正在使用的python解释器
    # args指定传给python命令行的参数，Path(__file__)是当前文件的路径，with_name用documents_server替换当前文件路径的文件名
    # 合起来就是运行当前目录下的documents_server.py文件
    parameters = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("documents_server.py"))],
    )
    # 按刚刚的配置启动子进程，同时返回reader、writer读写通道
    async with stdio_client(parameters) as (reader, writer):
        # 通过两个通道建立当前mcp客户端与mcp服务端的会话
        # MCP客户端可以认为就是当前这个document_service，MCP服务端就是documents_server.py的那个程序
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=30)) as session:
            # 同步等待握手初始化
            await session.initialize()
            # 向MCP服务询问提供了哪些工具
            tools = await session.list_tools()
            # 从工具中找到一名为read_document的工具
            definition = next(t for t in tools.tools if t.name == "read_document")
            # 记下当前的事件循环
            loop = asyncio.get_running_loop()
            # 定义工具远程读取文档
            def read_remote(**arguments):
                print(f"  [MCP 远程调用] {arguments}")
                # 调用这个函数的是agent循环
                # agent执行这个函数的时候，会把这个任务交给MCP客户端的事件循环，由事件循环负责
                # 意思是告诉事件循环“请你帮我发这个 MCP 请求。”
                # 这一行返回时，只能确定任务已经提交。事件循环可能已经把请求发出去了，也可能还没来得及发。
                future = asyncio.run_coroutine_threadsafe(
                    session.call_tool("read_document", arguments), loop
                )
                try:
                    # agent线程负责等待最终结果，而不是事件循环
                    # 这里特别容易搞混，需要注意
                    result = future.result(timeout=35)
                except TimeoutError:
                    # 超时取消
                    future.cancel()
                    raise
                if result.isError:
                    return {"ok": False, "error": "MCP读取资料失败，请检查文件名。"}
                if result.structuredContent is not None:
                    return result.structuredContent
                return {"ok": True, "content": [item.text for item in result.content if item.type == "text"]}

            registry.add(definition.name, definition.description or "读取旅行资料",
                         definition.inputSchema, read_remote)
            # 执行到 yield 时，document_service 暂停。
            # Python 开始执行调用方缩进里的 print(...)。
            # 这段时间，MCP 会话和子进程都还开着，所以也可以在这里调用登记好的工具。
            yield
