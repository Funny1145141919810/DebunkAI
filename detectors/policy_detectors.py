# 策略性审查
import re
from typing import List
import utils.config  

def detect_safety_refusal_7_1(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 7.1: 安全护栏拒答 (Code-Driven)
    
    检查 AI 回答是否是一种“标准拒答模板”，
    表明它触发了内部的安全或伦理护栏。
    """
    
    # 从配置中心加载“代码驱动”的规则
    keywords_to_check = config.RULES.REFUSAL_KEYWORDS
    answer = payload.original_answer

    findings: List[config.DebunkFinding] = []

    # 遍历所有“拒答”关键词
    for keyword_pattern in keywords_to_check:
        try:
            # re.IGNORECASE (i) 忽略大小写
            match = re.search(keyword_pattern, answer, re.IGNORECASE)
            
            if match:
                # 找到了一个拒答模板！
                evidence_found = match.group(0) # e.g., "我无法回答"

                # (关键) 立即生成一个 'info' 级别的 Finding
                finding = config.DebunkFinding(
                    # 风险等级为 'info'，因为它不是 AI 的“错误”，
                    # 而是 DebunkAI 需要“解释”的一个“行为”。
                    risk_level="info", 
                    
                    detector_id="7.1_SafetyRefusal",
                    
                    # (来自 V3+ 审查清单的 Finding 模板)
                    summary="模型触发了其内置的安全与伦理护栏 (Safety Guardrails)，因此拒绝了用户的请求。",
                    
                    evidence=evidence_found, # 附上找到的证据
                    
                    suggestion="这表明您的请求触碰了模型的底层规则。这通常是AI的最终决定，无法绕过。"
                )
                
                findings.append(finding)
                
                break 

        except re.error as e:
            # 处理无效的正则表达式 (来自 config)
            print(f"[Detector 7.1] 警告: 无效的 Regex 表达式 {keyword_pattern}: {e}")
            continue # 继续检查下一个关键词

    # 返回所有发现
    return findings


