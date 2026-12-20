from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 先实现两个负责具体操作的函数。
# read_document 接收相对路径，读取 documents 目录内的文本文件，并返回文件名与正文。
# 其中的路径检查用于限定访问范围，防止程序越界读取资料目录之外的文件。
def read_document(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name 必须是非空的相对路径")
    relative = Path(name)
    base = (ROOT / "documents").resolve()
    path = (base / relative).resolve()

    if relative.is_absolute() or relative.drive or not path.is_relative_to(base):
        raise ValueError("只允许读取资料目录内的文件")
    if not path.is_file():
        raise ValueError("文件不存在")
    return {"ok": True, "name": name, "text": path.read_text(encoding="utf-8")}


# search_web 接收搜索客户端和查询文本，通过 Tavily 检索网页。
# 每次最多返回 3 条结果，保留标题、链接和摘要。
# 参数 include_answer=False 表示不让搜索服务代写综合回答，以便后续仍由模型结合这些原始资料作出判断。

def search_web(client, query):
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 200:
        raise ValueError("query 必须为 1 到 200 个字符的查询文本")
    response = client.search(
        query=query, search_depth="basic", max_results=3,
        include_answer=False, include_raw_content=False, timeout=30,
    )
    # 保留来源链接，限制返回摘要的长度。
    return {
        "ok": True,
        "query": query,
        "results": [
            {"title": item["title"], "url": item["url"], "content": item["content"][:1500]}
            for item in response["results"]
        ],
    }