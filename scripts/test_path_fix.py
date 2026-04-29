"""
测试文件路径修复
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"), "src"))
sys.path.insert(0, os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"))

from tools.excel_reader import read_excel_audit_file

print("="*80)
print("测试文件路径处理")
print("="*80)
print()

# 测试1: 读取存在的文件（相对路径）
print("测试1: 使用相对路径读取 assets 目录下的文件")
try:
    result = read_excel_audit_file("test_audit_workpaper.xlsx")
    print("✓ 成功读取文件")
    import json
    data = json.loads(result)
    print(f"  - 工作表: {data['sheet_name']}")
    print(f"  - 总行数: {data['total_rows']}")
except Exception as e:
    print(f"✗ 读取失败: {e}")

print()

# 测试2: 使用完整路径
print("测试2: 使用完整路径读取")
try:
    result = read_excel_audit_file("assets/test_audit_workpaper.xlsx")
    print("✓ 成功读取文件")
    import json
    data = json.loads(result)
    print(f"  - 工作表: {data['sheet_name']}")
except Exception as e:
    print(f"✗ 读取失败: {e}")

print()

# 测试3: 读取不存在的文件（应该显示可用文件列表）
print("测试3: 尝试读取不存在的文件 sa10.xlsx")
try:
    result = read_excel_audit_file("sa10.xlsx")
    print("✓ 意外成功（文件不应该存在）")
except FileNotFoundError as e:
    print("✓ 正确抛出文件不存在错误")
    print(f"  错误信息包含可用文件列表: {'可用的Excel文件' in str(e)}")

print()
print("="*80)
print("测试完成")
print("="*80)
