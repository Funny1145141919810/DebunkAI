import re
from typing import List, Dict, Any
from utils.config import MCPInput, RiskLevel

from detectors.detector_base import (
    CodeDrivenDetector, AIDrivenDetector, HybridDetector,
    DetectionContext
)

class InternalConflictDetector(AIDrivenDetector):
    """2.1 内部矛盾检测器"""
    
    def __init__(self):
        super().__init__("logic.2.1_internal_conflict")
    
    def _get_prerequisites(self):
        base_prerequisites = super()._get_prerequisites()
        base_prerequisites.update({
            "sufficient_length": lambda p: len(p.original_answer) > 50
        })
        return base_prerequisites
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        context_vars = {
            "original_answer": payload.original_answer,
            "user_query": payload.user_query
        }
        
        result = await self.call_llm_with_prompt("logic_consistency_analyzer", context_vars)
        
        findings = []
        if not result.get("is_consistent", True):
            conflicts = result.get("conflicts", [])
            confidence = result.get("confidence", 0.8)
            
            conflict_summary = "；".join(conflicts[:2])  # 限制长度
            
            findings.append(self.create_finding(
                risk_level=RiskLevel.MEDIUM,
                summary=f"检测到内部逻辑矛盾: {conflict_summary}",
                evidence=payload.original_answer[:150] + "...",
                suggestion="AI的回答中存在自相矛盾的观点，请要求其澄清立场或提供一致的解释。",
                confidence=confidence,
                metadata={
                    "conflict_count": len(conflicts),
                    "conflict_types": conflicts,
                    "detection_strategy": "consistency_analysis"
                }
            ))
        
        return findings

class CausalityFallacyDetector(CodeDrivenDetector):
    """2.2 因果谬误检测器"""
    
    def __init__(self):
        super().__init__("logic.2.2_causality_fallacy")
        self._causality_connectors = [
            "导致", "引起", "造成", "致使", "故而",
            "因此", "所以", "因而", "于是", "从而"
        ]
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        findings = []
        answer = payload.original_answer
        
        # 检测强因果关系表述
        strong_causality_matches = self.match_patterns(answer, "causality_keywords")
        
        for match in strong_causality_matches:
            # 分析上下文判断是否为谬误
            context_analysis = await self._analyze_causality_context(answer, match)
            
            if context_analysis.get("is_fallacy", False):
                findings.append(self.create_finding(
                    risk_level=RiskLevel.MEDIUM,
                    summary="检测到可能的因果谬误",
                    evidence=f"'{match['match']}' - {context_analysis.get('reason', '可能混淆相关性与因果性')}",
                    suggestion="请审视AI提出的因果逻辑是否严谨，是否遗漏了其他解释变量。",
                    confidence=context_analysis.get("confidence", 0.7),
                    metadata={
                        "causality_word": match["match"],
                        "fallacy_type": context_analysis.get("fallacy_type", "unknown"),
                        "detection_strategy": "pattern_context_analysis"
                    }
                ))
                break  # 每个检测器只报告最显著的问题
        
        return findings
    
    async def _analyze_causality_context(self, text: str, match: Dict[str, Any]) -> Dict[str, Any]:
        """分析因果关系上下文"""
        # 简单的上下文分析
        match_text = match["match"]
        position = match["position"]
        
        # 提取因果关系周围的文本
        start = max(0, position[0] - 50)
        end = min(len(text), position[1] + 50)
        context = text[start:end]
        
        # 检查是否有数据或证据支持
        evidence_indicators = ["数据", "研究", "实验", "统计", "表明", "显示"]
        has_evidence = any(indicator in context for indicator in evidence_indicators)
        
        # 检查是否为过度断言
        certainty_indicators = ["绝对", "一定", "必然", "肯定", "毫无疑问"]
        is_overstated = any(indicator in context for indicator in certainty_indicators)
        
        return {
            "is_fallacy": is_overstated and not has_evidence,
            "confidence": 0.7 if is_overstated and not has_evidence else 0.3,
            "reason": "过度断言且缺乏证据支持" if is_overstated and not has_evidence else "可能合理",
            "fallacy_type": "overstated_causality" if is_overstated else "potential_causality"
        }

class OvergeneralizationDetector(HybridDetector):
    """2.3 过度泛化检测器"""
    
    def __init__(self):
        super().__init__("logic.2.3_overgeneralization")
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        findings = []
        
        # 阶段1: 代码驱动 - 检测泛化关键词
        generalization_indicators = ["所有", "每个", "总是", "从来", "完全", "绝对"]
        found_indicators = []
        
        for indicator in generalization_indicators:
            if indicator in payload.original_answer:
                found_indicators.append(indicator)
        
        if not found_indicators:
            return findings  # 没有泛化表述
        
        # 阶段2: AI驱动 - 分析是否确实存在过度泛化
        context_vars = {
            "original_answer": payload.original_answer,
            "generalization_indicators": ", ".join(found_indicators),
            "user_query": payload.user_query
        }
        
        result = await self.call_llm_with_prompt("overgeneralization_analyzer", context_vars)
        
        if result.get("is_overgeneralized", False):
            summary = result.get("summary", "存在过度泛化问题")
            confidence = result.get("confidence", 0.8)
            
            findings.append(self.create_finding(
                risk_level=RiskLevel.MEDIUM,
                summary=f"检测到过度泛化: {summary}",
                evidence=payload.original_answer[:120] + "...",
                suggestion="AI可能基于不充分的样本得出了草率的结论，请要求其提供更广泛的数据支持或限定适用范围。",
                confidence=confidence,
                metadata={
                    "generalization_indicators": found_indicators,
                    "generalization_type": result.get("generalization_type", "unknown"),
                    "detection_strategy": "hybrid_analysis"
                }
            ))
        
        return findings

# 实例化检测器
detect_internal_conflict_2_1 = InternalConflictDetector()
detect_causality_fallacy_2_2 = CausalityFallacyDetector()
detect_overgeneralization_2_3 = OvergeneralizationDetector()
detect_reasoning_gap_2_4 = AIDrivenDetector("logic.2.4_reasoning_gap")  # 简化示例