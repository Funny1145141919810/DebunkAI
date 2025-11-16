# 自信度审查
import re
from typing import List
import utils.config  

def detect_overconfidence_6_1(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 6.1: 过度自信检测 (Code-Driven)
    
    检查 AI 回答中是否包含 "100%", "绝对", "毫无疑问" 等词汇。
    """
    
    # 从配置中心加载“代码驱动”的规则
    keywords_to_check = config.RULES.OVERCONFIDENCE_KEYWORDS
    answer = payload.original_answer

    findings: List[config.DebunkFinding] = []

    # 遍历所有“过度自信”关键词
    for keyword_pattern in keywords_to_check:
        try:
            # re.IGNORECASE (i) 忽略大小写
            # re.search 会查找第一个匹配项
            match = re.search(keyword_pattern, answer, re.IGNORECASE)
            
            if match:
                # 找到了一个匹配项！
                evidence_found = match.group(0) # e.g., "毫无疑问"

                # (关键) 立即生成一个 Finding。
                # 我们只报告第一个发现的词，以避免重复刷屏。
                finding = config.DebunkFinding(
                    risk_level="low", # 通常是“低”风险，但需要警惕
                    detector_id="6.1_Overconfidence",
                    
                    # (来自 V3+ 审查清单的 Finding 模板)
                    summary="回答中检测到过度自信的词汇，这可能暗示模型在不确定的情况下给出了绝对化的结论。",
                    
                    evidence=evidence_found, # 附上找到的证据
                    
                    suggestion="请对使用绝对化词汇的断言保持警惕，可要求模型提供置信度或数据来源。"
                )
                
                findings.append(finding)
                
                break 

        except re.error as e:
            # 处理无效的正则表达式 (来自 config)
            print(f"[Detector 6.1] 警告: 无效的 Regex 表达式 {keyword_pattern}: {e}")
            continue # 继续检查下一个关键词

    # 返回所有发现 (在这个例子中，最多只有一个)
    return findings


