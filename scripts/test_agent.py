"""
测试审计审阅Agent的功能
"""
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"), "src"))
sys.path.insert(0, os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects"))

from src.agents.agent import build_agent
from langchain_core.messages import HumanMessage

def test_agent():
    print("="*80)
    print("开始测试审计审阅Agent")
    print("="*80)
    print()

    # 构建Agent
    print("1. 正在构建Agent...")
    try:
        agent = build_agent()
        print("✓ Agent构建成功")
    except Exception as e:
        print(f"✗ Agent构建失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()

    # 测试1: 读取Excel文件
    print("2. 测试读取Excel文件...")
    try:
        msg1 = HumanMessage(content="请读取 assets/test_audit_workpaper.xlsx 这个审计底稿文件")
        print(f"   用户输入: {msg1.content}")

        response = agent.invoke({
            "messages": [msg1],
            "configurable": {"thread_id": "test-thread-1"}
        })
        print(f"   Agent响应: {response['messages'][-1].content[:200]}...")
        print("   ✓ 读取Excel测试通过")
    except Exception as e:
        print(f"   ✗ 读取Excel失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()

    # 测试2: 提取审计程序列
    print("3. 测试提取审计程序列...")
    try:
        msg2 = HumanMessage(content="请从这个文件中提取A列的标准审计程序和C列的实际执行程序")
        print(f"   用户输入: {msg2.content}")

        response = agent.invoke({
            "messages": [msg1, msg2],
            "configurable": {"thread_id": "test-thread-1"}
        })
        print(f"   Agent响应: {response['messages'][-1].content[:200]}...")
        print("   ✓ 提取程序列测试通过")
    except Exception as e:
        print(f"   ✗ 提取程序列失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()

    # 测试3: 批量审阅
    print("4. 测试批量审阅审计程序...")
    try:
        msg3 = HumanMessage(content="请对提取出的审计程序进行批量审阅，判断执行程序是否符合标准")
        print(f"   用户输入: {msg3.content}")

        response = agent.invoke({
            "messages": [msg1, msg2, msg3],
            "configurable": {"thread_id": "test-thread-1"}
        })
        result_content = response['messages'][-1].content
        print(f"   Agent响应: {result_content[:300]}...")
        print("   ✓ 批量审阅测试通过")
    except Exception as e:
        print(f"   ✗ 批量审阅失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()

    # 测试4: 生成报告
    print("5. 测试生成复核报告...")
    try:
        msg4 = HumanMessage(content="请根据审阅结果生成一份审计复核报告，并保存到 assets/audit_review_report.md")
        print(f"   用户输入: {msg4.content}")

        response = agent.invoke({
            "messages": [msg1, msg2, msg3, msg4],
            "configurable": {"thread_id": "test-thread-1"}
        })
        result_content = response['messages'][-1].content
        print(f"   Agent响应: {result_content[:300]}...")
        print("   ✓ 生成报告测试通过")
    except Exception as e:
        print(f"   ✗ 生成报告失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()
    print("="*80)
    print("所有测试通过！")
    print("="*80)

    return True

if __name__ == "__main__":
    success = test_agent()
    sys.exit(0 if success else 1)
