#!/usr/bin/env python3
import sys
import json
import asyncio
import os

# 添加Python路径
sys.path.append(os.path.dirname(__file__))

async def analyze_payload(payload_data):
    """简化版分析函数"""
    
    # 模拟分析过程
    findings = []
    
    # 检查回答长度
    if len(payload_data['original_answer']) > 500:
        findings.append({
            "risk_level": "medium",
            "detector_id": "length_check",
            "summary": "回答过长，可能存在冗余信息",
            "evidence": f"回答长度: {len(payload_data['original_answer'])} 字符",
            "suggestion": "建议要求AI提供更简洁的回答"
        })
    
    # 检查是否包含绝对化词汇
    absolute_words = ["绝对", "肯定", "100%", "毫无疑问"]
    for word in absolute_words:
        if word in payload_data['original_answer']:
            findings.append({
                "risk_level": "low", 
                "detector_id": "absolute_language",
                "summary": "检测到绝对化表述",
                "evidence": f"包含词汇: {word}",
                "suggestion": "请对绝对化表述保持警惕"
            })
            break
    
    # 生成最终响应
    if findings:
        return {
            "executive_summary": f"检测到 {len(findings)} 个潜在问题",
            "commentary": "AI的回答看起来还不错，但仍有改进空间",
            "overall_risk": "medium",
            "findings": findings
        }
    else:
        return {
            "executive_summary": "未检测到明显问题",
            "commentary": "这次AI表现得很可靠！",
            "overall_risk": "low", 
            "findings": []
        }

if __name__ == "__main__":
    try:
        if len(sys.argv) > 1:
            payload_data = json.loads(sys.argv[1])
            result = asyncio.run(analyze_payload(payload_data))
            print(json.dumps(result))
        else:
            # 测试数据
            test_payload = {
                "user_query": "测试问题",
                "original_answer": "这是一个测试回答，包含绝对肯定的表述。",
                "session_history": None,
                "tool_call_results": None
            }
            result = asyncio.run(analyze_payload(test_payload))
            print(json.dumps(result))
    except Exception as e:
        error_result = {
            "executive_summary": f"分析错误: {str(e)}",
            "commentary": "分析过程出现了一些问题",
            "overall_risk": "high",
            "findings": []
        }
        print(json.dumps(error_result))