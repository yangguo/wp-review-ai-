"""
Excel读取工具 - 用于读取审计底稿Excel文件
"""
import os
from typing import Optional, Dict, List
from langchain.tools import tool
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context

def _read_excel_data(file_path: str, sheet_name: Optional[str] = None) -> Dict:
    """
    读取Excel文件的内部函数

    Args:
        file_path: Excel文件路径（支持相对路径和绝对路径）
        sheet_name: 工作表名称，不指定则读取活动工作表

    Returns:
        包含Excel数据的字典
    """
    try:
        import openpyxl
    except ImportError:
        # 如果没有安装openpyxl，先安装
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "uv", "pip", "install", "openpyxl"])
        import openpyxl

    # 处理文件路径 - 支持多种路径格式
    workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")

    # 如果是绝对路径，直接使用
    if os.path.isabs(file_path):
        full_path = file_path
    else:
        # 相对路径，尝试以下位置：
        # 1. assets/ 目录（推荐）
        # 2. 根目录
        # 3. 直接使用工作目录
        possible_paths = [
            os.path.join(workspace_path, "assets", file_path),  # assets/
            os.path.join(workspace_path, file_path),             # 根目录
            os.path.join(os.getcwd(), file_path)                 # 当前工作目录
        ]

        full_path = None
        for path in possible_paths:
            if os.path.exists(path):
                full_path = path
                break

        if full_path is None:
            # 都不存在，使用第一个可能的路径作为报错信息
            full_path = os.path.join(workspace_path, file_path)

    if not os.path.exists(full_path):
        # 列出可用的Excel文件
        available_files = []
        for search_dir in [workspace_path, os.path.join(workspace_path, "assets")]:
            if os.path.exists(search_dir):
                for f in os.listdir(search_dir):
                    if f.endswith(('.xlsx', '.xls')):
                        available_files.append(os.path.join(search_dir, f))

        error_msg = f"Excel文件不存在: {full_path}\n"
        if available_files:
            error_msg += "\n可用的Excel文件：\n"
            for f in available_files:
                error_msg += f"  - {f}\n"
        else:
            error_msg += "\n提示：请先将Excel文件上传到 assets/ 或根目录\n"

        raise FileNotFoundError(error_msg)

    # 读取工作簿
    wb = openpyxl.load_workbook(file_path, data_only=True)

    # 选择工作表
    if sheet_name:
        if sheet_name not in wb.sheetnames:
            available_sheets = ", ".join(wb.sheetnames)
            raise ValueError(f"工作表 '{sheet_name}' 不存在。可用工作表: {available_sheets}")
        ws = wb[sheet_name]
    else:
        ws = wb.active

    # 读取所有单元格数据
    data = []
    headers = []

    # 遍历所有行
    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        # 第一行作为表头
        if row_idx == 1:
            headers = [str(cell) if cell is not None else f"列_{i+1}"
                      for i, cell in enumerate(row)]
            continue

        # 跳过空行
        if not any(row):
            continue

        row_data = {headers[i]: cell for i, cell in enumerate(row)}
        row_data["_row_number"] = row_idx
        data.append(row_data)

    wb.close()

    return {
        "sheet_name": ws.title,
        "total_rows": len(data),
        "headers": headers,
        "data": data
    }


@tool
def list_excel_files() -> str:
    """
    列出系统中所有可用的Excel文件

    Returns:
        JSON格式的可用Excel文件列表
    """
    import json

    workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
    available_files = []

    # 搜索目录列表
    search_dirs = [
        workspace_path,
        os.path.join(workspace_path, "assets"),
        os.getcwd()
    ]

    for search_dir in search_dirs:
        if not os.path.exists(search_dir):
            continue

        # 避免重复 - 使用文件名集合
        seen = set()

        try:
            for f in os.listdir(search_dir):
                if f.endswith(('.xlsx', '.xls')) and f not in seen:
                    full_path = os.path.join(search_dir, f)
                    rel_path = os.path.relpath(full_path, workspace_path)
                    file_size = os.path.getsize(full_path)

                    available_files.append({
                        "filename": f,
                        "relative_path": rel_path,
                        "full_path": full_path,
                        "size_bytes": file_size,
                        "size_kb": round(file_size / 1024, 2)
                    })
                    seen.add(f)
        except PermissionError:
            continue

    # 按文件名排序
    available_files.sort(key=lambda x: x["filename"])

    return json.dumps({
        "success": True,
        "total_files": len(available_files),
        "workspace_path": workspace_path,
        "files": available_files,
        "message": f"找到 {len(available_files)} 个Excel文件" if available_files else "未找到任何Excel文件，请先上传审计底稿文件"
    }, ensure_ascii=False, indent=2)


@tool
def read_excel_audit_file(file_path: str, sheet_name: Optional[str] = None) -> str:
    """
    读取审计底稿Excel文件，提取关键审计程序信息

    Args:
        file_path: Excel文件路径。可以是绝对路径或相对于assets目录的相对路径
        sheet_name: (可选) 工作表名称，如果不指定则读取活动工作表

    Returns:
        JSON格式的审计底稿数据，包含表头和所有行的数据
    """
    import json
    ctx = request_context.get() or new_context(method="read_excel_audit_file")

    try:
        result = _read_excel_data(file_path, sheet_name)

        # 格式化输出
        output = {
            "success": True,
            "sheet_name": result["sheet_name"],
            "total_rows": result["total_rows"],
            "headers": result["headers"],
            "sample_data": result["data"][:5] if len(result["data"]) > 5 else result["data"]
        }

        return json.dumps(output, ensure_ascii=False, indent=2)

    except FileNotFoundError as e:
        return json.dumps({"success": False, "error": f"文件未找到: {str(e)}"}, ensure_ascii=False)
    except ValueError as e:
        return json.dumps({"success": False, "error": f"参数错误: {str(e)}"}, ensure_ascii=False)
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        return json.dumps({
            "success": False,
            "error": f"读取Excel文件失败: {str(e)}",
            "detail": error_detail
        }, ensure_ascii=False)


@tool
def get_audit_procedure_columns(file_path: str, standard_col: str = "A", execution_col: str = "C") -> str:
    """
    从审计底稿中提取标准审计程序列和执行程序列的内容

    Args:
        file_path: Excel文件路径
        standard_col: 标准审计程序所在的列（如 "A"）
        execution_col: 执行程序所在的列（如 "C"）

    Returns:
        包含标准程序和执行程序对照关系的JSON数据
    """
    ctx = request_context.get() or new_context(method="get_audit_procedure_columns")

    try:
        import openpyxl
    except ImportError:
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "uv", "pip", "install", "openpyxl"])
        import openpyxl

    # 处理文件路径 - 与read_excel_audit_file保持一致
    workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")

    if os.path.isabs(file_path):
        full_path = file_path
    else:
        # 尝试多个可能的路径
        possible_paths = [
            os.path.join(workspace_path, "assets", file_path),
            os.path.join(workspace_path, file_path),
            os.path.join(os.getcwd(), file_path)
        ]

        full_path = None
        for path in possible_paths:
            if os.path.exists(path):
                full_path = path
                break

        if full_path is None:
            full_path = os.path.join(workspace_path, file_path)

    if not os.path.exists(full_path):
        # 列出可用的Excel文件
        available_files = []
        for search_dir in [workspace_path, os.path.join(workspace_path, "assets")]:
            if os.path.exists(search_dir):
                for f in os.listdir(search_dir):
                    if f.endswith(('.xlsx', '.xls')):
                        available_files.append(os.path.join(search_dir, f))

        error_msg = f"Excel文件不存在: {full_path}\n"
        if available_files:
            error_msg += "\n可用的Excel文件：\n"
            for f in available_files:
                error_msg += f"  - {f}\n"
        else:
            error_msg += "\n提示：请先将Excel文件上传到 assets/ 或根目录\n"

        raise FileNotFoundError(error_msg)

    file_path = full_path  # 使用找到的路径

    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active

    # 获取列索引（A=1, B=2, C=3...）
    def col_to_index(col_str):
        index = 0
        for char in col_str.upper():
            index = index * 26 + (ord(char) - ord('A') + 1)
        return index

    std_col_idx = col_to_index(standard_col)
    exec_col_idx = col_to_index(execution_col)

    # 读取数据
    procedures = []
    for row_idx in range(2, ws.max_row + 1):  # 从第2行开始（跳过表头）
        std_cell = ws.cell(row=row_idx, column=std_col_idx)
        exec_cell = ws.cell(row=row_idx, column=exec_col_idx)

        std_value = std_cell.value if std_cell.value else ""
        exec_value = exec_cell.value if exec_cell.value else ""

        # 跳过空行
        if not std_value and not exec_value:
            continue

        procedures.append({
            "row": row_idx,
            "standard": str(std_value).strip() if std_value else "",
            "execution": str(exec_value).strip() if exec_value else ""
        })

    wb.close()

    import json
    return json.dumps({
        "success": True,
        "total_procedures": len(procedures),
        "procedures": procedures
    }, ensure_ascii=False, indent=2)
