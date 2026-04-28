"""
创建测试用的审计底稿Excel文件
"""
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
import os

workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
test_file_path = os.path.join(workspace_path, "assets", "test_audit_workpaper.xlsx")

# 确保assets目录存在
os.makedirs(os.path.dirname(test_file_path), exist_ok=True)

# 创建工作簿
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "审计程序复核"

# 设置列标题
headers = ["标准审计程序", "序号", "实际执行程序"]
ws.append(headers)

# 设置标题样式
header_font = Font(bold=True, size=11)
header_alignment = Alignment(horizontal='center', vertical='center')
border_style = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

for col_num, header in enumerate(headers, start=1):
    cell = ws.cell(row=1, column=col_num)
    cell.font = header_font
    cell.alignment = header_alignment
    cell.border = border_style

# 添加测试数据
test_data = [
    [
        "检查现金日记账与银行对账单是否一致",
        "1",
        "核对现金日记账期末余额与银行对账单余额，编制银行存款余额调节表，测试调节项目的真实性和准确性"
    ],
    [
        "抽查大额现金收支",
        "2",
        "抽查金额超过5万元的现金收支凭证，检查凭证审批手续是否齐全，金额是否准确"
    ],
    [
        "核实银行存款余额",
        "3",
        "获取银行对账单，与银行存款日记账核对，编制银行存款余额调节表"
    ],
    [
        "检查库存现金盘点表",
        "4",
        "监盘库存现金，编制现金盘点表，检查盘点表是否与账面余额一致"
    ],
    [
        "测试现金收付的内部控制",
        "5",
        "观察现金收付过程，检查审批、记录、保管等不相容职务是否分离"
    ],
    [
        "核实其他货币资金",
        "6",
        "检查银行承兑汇票保证金等其它货币资金的存在性和完整性"
    ],
    [
        "检查现金折扣",
        "7",
        "抽查享受现金折扣的凭证，验证折扣计算是否准确，会计处理是否正确"
    ],
    [
        "验证现金流量表的准确性",
        "8",
        "重新计算现金流量表中各项金额，检查是否与现金日记账、银行对账单等原始凭证一致"
    ]
]

# 添加数据行
for row_num, data in enumerate(test_data, start=2):
    ws.append(data)
    for col_num in range(1, 4):
        cell = ws.cell(row=row_num, column=col_num)
        cell.alignment = Alignment(vertical='top', wrap_text=True)
        cell.border = border_style

# 设置列宽
ws.column_dimensions['A'].width = 50
ws.column_dimensions['B'].width = 10
ws.column_dimensions['C'].width = 60

# 保存文件
wb.save(test_file_path)
print(f"测试文件已创建: {test_file_path}")
