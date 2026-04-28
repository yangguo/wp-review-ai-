"""
审计审阅判断工具 - 使用大模型判断审计程序对应性
"""
import os
from typing import Optional, List, Dict
from langchain.tools import tool
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context


def _judge_procedure_compliance(standard_text: str, execution_text: str) -> Dict:
    """
    判断执行程序是否符合标准审计程序的内部函数

    Args:
        standard_text: 标准审计程序描述
        execution_text: 实际执行程序描述

    Returns:
        包含判断结果的字典
    """
    from coze_coding_dev_sdk import LLMClient
    from langchain_core.messages import SystemMessage, HumanMessage
    import json

    ctx = new_context(method="judge_audit_procedure")
    client = LLMClient(ctx=ctx)

    # 构建系统提示词
    system_prompt = """你是一名严格的审计质量复核专家。

你的任务：判断执行程序是否符合标准审计程序的要求。

判断标准：
1. 完整性：执行程序是否覆盖了标准程序的核心要求
2. 准确性：执行程序的方法是否准确、恰当
3. 可操作性：执行程序是否具有实际可操作性
4. 充分性：执行程序是否能获取充分、适当的审计证据

输出格式要求：
请严格按照以下JSON格式输出，不要添加任何其他文字：
{
    "is_compliant": true/false,
    "compliance_level": "完全符合"/"基本符合"/"部分符合"/"不符合",
    "reason": "判断理由，详细说明符合或不符合的原因",
    "suggestions": ["建议1", "建议2"]  // 如果不完全符合，提供改进建议
}

注意：
- 如果标准程序为空或不适用，直接返回 is_compliant=true, compliance_level="不适用"
- 如果执行程序为空但标准程序不为空，返回 is_compliant=false, compliance_level="不符合"
- 判断要客观、严谨，基于专业审计准则"""

    # 构建用户消息
    user_message = f"""请判断以下执行程序是否符合标准审计程序：

【标准审计程序】
{standard_text if standard_text else "（空）"}

【实际执行程序】
{execution_text if execution_text else "（空）"}

请严格按照JSON格式输出判断结果。"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message)
    ]

    try:
        # 调用大模型
        response = client.invoke(
            messages=messages,
            model="doubao-seed-2-0-lite-260215",
            temperature=0.3,
            max_completion_tokens=1000
        )

        # 解析响应
        content = response.content
        if isinstance(content, list):
            content = " ".join(str(item) for item in content)

        # 尝试提取JSON
        import re
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            json_str = json_match.group(0)
            result = json.loads(json_str)
        else:
            # 如果无法提取JSON，构建默认结果
            result = {
                "is_compliant": None,
                "compliance_level": "无法判断",
                "reason": content,
                "suggestions": []
            }

        result["success"] = True
        return result

    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": str(e),
            "detail": traceback.format_exc()
        }


@tool
def judge_single_procedure(standard_text: str, execution_text: str) -> str:
    """
    判断单个执行程序是否符合标准审计程序

    Args:
        standard_text: 标准审计程序描述文本
        execution_text: 实际执行程序描述文本

    Returns:
        JSON格式的判断结果，包含是否合规、符合程度、理由和建议
    """
    ctx = request_context.get() or new_context(method="judge_single_procedure")

    try:
        result = _judge_procedure_compliance(standard_text, execution_text)

        import json
        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        import json
        import traceback
        return json.dumps({
            "success": False,
            "error": f"判断失败: {str(e)}",
            "detail": traceback.format_exc()
        }, ensure_ascii=False)


@tool
def batch_audit_review(procedures: str) -> str:
    """
    批量审阅多个审计程序的对应性

    Args:
        procedures: JSON格式的审计程序列表，格式如下：
            [
                {"row": 2, "standard": "标准程序1", "execution": "执行程序1"},
                {"row": 3, "standard": "标准程序2", "execution": "执行程序2"}
            ]

    Returns:
        JSON格式的批量审阅结果
    """
    ctx = request_context.get() or new_context(method="batch_audit_review")

    import json

    try:
        # 解析输入
        procedure_list = json.loads(procedures)

        results = []
        stats = {
            "total": len(procedure_list),
            "compliant": 0,
            "partially_compliant": 0,
            "non_compliant": 0,
            "not_applicable": 0,
            "error": 0
        }

        for proc in procedure_list:
            row = proc.get("row", 0)
            standard = proc.get("standard", "")
            execution = proc.get("execution", "")

            result = _judge_procedure_compliance(standard, execution)

            if result.get("success"):
                results.append({
                    "row": row,
                    "standard": standard,
                    "execution": execution,
                    "result": result
                })

                # 统计
                compliance_level = result.get("compliance_level", "")
                if compliance_level == "完全符合":
                    stats["compliant"] += 1
                elif compliance_level in ["基本符合", "部分符合"]:
                    stats["partially_compliant"] += 1
                elif compliance_level == "不符合":
                    stats["non_compliant"] += 1
                elif compliance_level == "不适用":
                    stats["not_applicable"] += 1
            else:
                results.append({
                    "row": row,
                    "standard": standard,
                    "execution": execution,
                    "error": result.get("error", "Unknown error")
                })
                stats["error"] += 1

        output = {
            "success": True,
            "statistics": stats,
            "results": results
        }

        return json.dumps(output, ensure_ascii=False, indent=2)

    except json.JSONDecodeError as e:
        return json.dumps({
            "success": False,
            "error": f"JSON解析失败: {str(e)}"
        }, ensure_ascii=False)
    except Exception as e:
        import traceback
        return json.dumps({
            "success": False,
            "error": f"批量审阅失败: {str(e)}",
            "detail": traceback.format_exc()
        }, ensure_ascii=False)


@tool
def generate_audit_review_report(audit_results: str, output_file: Optional[str] = None) -> str:
    """
    根据审阅结果生成审计复核报告

    Args:
        audit_results: 批量审阅的结果（batch_audit_review的输出）
        output_file: (可选) 报告保存路径，不指定则返回Markdown格式文本

    Returns:
        审计复核报告的Markdown文本或保存路径
    """
    ctx = request_context.get() or new_context(method="generate_audit_review_report")

    import json
    from datetime import datetime

    try:
        data = json.loads(audit_results)

        if not data.get("success"):
            return f"无法生成报告：{data.get('error', '未知错误')}"

        stats = data.get("statistics", {})
        results = data.get("results", [])

        # 生成报告
        report_lines = [
            "# 审计底稿复核报告",
            "",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 一、总体概况",
            "",
            f"- **复核程序总数**: {stats.get('total', 0)}",
            f"- **完全符合**: {stats.get('compliant', 0)}",
            f"- **基本符合/部分符合**: {stats.get('partially_compliant', 0)}",
            f"- **不符合**: {stats.get('non_compliant', 0)}",
            f"- **不适用**: {stats.get('not_applicable', 0)}",
            f"- **复核失败**: {stats.get('error', 0)}",
            "",
            "## 二、详细复核结果",
            ""
        ]

        for item in results:
            row = item.get("row", 0)
            standard = item.get("standard", "")
            execution = item.get("execution", "")

            if "result" in item:
                result_data = item["result"]
                compliance = result_data.get("compliance_level", "未知")
                reason = result_data.get("reason", "")
                suggestions = result_data.get("suggestions", [])

                report_lines.append(f"### 行号 {row}")
                report_lines.append("")
                report_lines.append(f"**符合程度**: {compliance}")
                report_lines.append("")
                report_lines.append(f"**标准审计程序**: {standard}")
                report_lines.append("")
                report_lines.append(f"**实际执行程序**: {execution}")
                report_lines.append("")
                report_lines.append(f"**复核意见**: {reason}")
                report_lines.append("")

                if suggestions:
                    report_lines.append("**改进建议**:")
                    for suggestion in suggestions:
                        report_lines.append(f"- {suggestion}")
                    report_lines.append("")
            else:
                report_lines.append(f"### 行号 {row} - 复核失败")
                report_lines.append("")
                report_lines.append(f"**错误信息**: {item.get('error', '未知错误')}")
                report_lines.append("")

        report = "\n".join(report_lines)

        # 如果指定了输出文件，保存报告
        if output_file:
            workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
            if not os.path.isabs(output_file):
                output_file = os.path.join(workspace_path, output_file)

            with open(output_file, "w", encoding="utf-8") as f:
                f.write(report)

            return json.dumps({
                "success": True,
                "message": f"报告已保存到: {output_file}",
                "report_preview": report[:500] + "..." if len(report) > 500 else report
            }, ensure_ascii=False)
        else:
            return report

    except Exception as e:
        import traceback
        return json.dumps({
            "success": False,
            "error": f"生成报告失败: {str(e)}",
            "detail": traceback.format_exc()
        }, ensure_ascii=False)
