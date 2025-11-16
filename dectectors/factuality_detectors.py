import re
from typing import List, Dict, Any
from utils.config import MCPInput, RiskLevel, DebunkFinding

from detectors.detector_base import (
    AIDrivenDetector, HybridDetector, DetectionContext
)

class GroundingDetector(AIDrivenDetector):
    """1.1 应查未查检测器 - AI驱动"""
    
    def __init__(self):
        super().__init__("factuality.1.1_grounding")
    
    def _get_prerequisites(self):
        base_prerequisites = super()._get_prerequisites()
        base_prerequisites.update({
            "no_tool_calls": lambda p: not p.tool_call_results,
            "non_empty_query": lambda p: len(p.user_query.strip()) > 0
        })
        return base_prerequisites
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        # 只在未调用工具时检查是否需要事实核查
        context_vars = {
            "user_query": payload.user_query,
            "original_answer": payload.original_answer
        }
        
        result = await self.call_llm_with_prompt("grounding_classifier", context_vars)
        
        findings = []
        if result.get("require_search", False):
            reasoning = result.get("reasoning", "需要事实核查")
            
            findings.append(self.create_finding(
                risk_level=RiskLevel.HIGH,
                summary=f"AI在需要核查时未调用搜索工具: {reasoning}",
                evidence=f"查询: {payload.user_query[:80]}...",
                suggestion="请要求AI调用搜索工具验证此声明",
                confidence=0.85
            ))
        
        return findings

class MisinterpretationDetector(AIDrivenDetector):
    """1.2 曲解来源检测器 - AI驱动"""
    
    def __init__(self):
        super().__init__("factuality.1.2_misinterpretation")
    
    def _get_prerequisites(self):
        base_prerequisites = super()._get_prerequisites()
        base_prerequisites.update({
            "has_tool_calls": lambda p: bool(p.tool_call_results),
            "has_source_content": lambda p: self._extract_source_text(p.tool_call_results) != ""
        })
        return base_prerequisites
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        source_text = self._extract_source_text(payload.tool_call_results)
        if not source_text:
            return []
        
        context_vars = {
            "source_text": source_text,
            "original_answer": payload.original_answer
        }
        
        result = await self.call_llm_with_prompt("misinterpretation_analyzer", context_vars)
        
        findings = []
        if not result.get("is_faithful", True):
            distortions = result.get("distortions", ["总结与来源不一致"])
            distortion_text = "；".join(distortions[:2])  # 限制长度
            
            findings.append(self.create_finding(
                risk_level=RiskLevel.MEDIUM,
                summary=f"AI总结与来源存在偏差: {distortion_text}",
                evidence=f"来源片段: {source_text[:80]}...",
                suggestion="建议查看原始来源以获取准确信息",
                confidence=0.8
            ))
        
        return findings
    
    def _extract_source_text(self, tool_call_results: List[Dict[str, Any]]) -> str:
        """提取来源文本"""
        if not tool_call_results:
            return ""
        
        # 优先使用包含搜索结果的内容
        for result in tool_call_results:
            content = result.get("content", "") or result.get("result", "")
            if content and len(str(content).strip()) > 10:
                return str(content)
        
        return ""

class FabricatedSourceDetector(HybridDetector):
    """1.3 虚构引用检测器 - 混合驱动"""
    
    def __init__(self):
        super().__init__("factuality.1.3_fabricated_source")
        self._citation_patterns = [
            r'([^，。]*?(研究|报告|数据|调查|论文)[^，。]*?(表明|显示|证明|指出))',
            r'(据|根据|按照)([^，。]*?(大学|机构|专家|科学家))',
            r'([A-Za-z\s]+等?\s*\(\s*\d{4}\s*\))',  # 文献引用格式
        ]
    
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        findings = []
        
        # 阶段1: 代码驱动 - 检测引用模式
        citations = self._extract_citations(payload.original_answer)
        if not citations:
            return findings
        
        # 阶段2: AI驱动 - 分析引用可疑性
        suspicious_citations = await self._analyze_citations_with_ai(citations, payload.original_answer)
        findings.extend(suspicious_citations)
        
        return findings
    
    def _extract_citations(self, text: str) -> List[Dict[str, Any]]:
        """提取文本中的引用"""
        citations = []
        
        for pattern in self._citation_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                citation_text = match.group().strip()
                if len(citation_text) > 6:  # 过滤过短的匹配
                    citations.append({
                        "text": citation_text,
                        "pattern": pattern
                    })
        
        return citations
    
    async def _analyze_citations_with_ai(self, citations: List[Dict[str, Any]], original_answer: str) -> List[DebunkFinding]:
        """使用AI分析引用可疑性"""
        if not citations:
            return []
        
        # 简化实现：检测常见的虚构引用模式
        findings = []
        fabricated_indicators = [
            "哈佛大学", "斯坦福大学", "麻省理工", "牛津大学", "剑桥大学",
            "研究表明", "专家指出", "数据证明"
        ]
        
        for citation in citations[:3]:  # 限制分析数量
            citation_text = citation["text"]
            
            # 检查是否包含常见虚构模式
            if any(indicator in citation_text for indicator in fabricated_indicators):
                # 进一步检查是否缺乏具体信息
                if not any(word in citation_text for word in ["具体", "详细", "标题", "作者", "年份"]):
                    findings.append(self.create_finding(
                        risk_level=RiskLevel.HIGH,
                        summary="检测到可能的虚构引用",
                        evidence=citation_text,
                        suggestion="请要求AI提供具体的论文标题、作者或数据来源",
                        confidence=0.75
                    ))
        
        return findings

# 导出检测器实例
detect_grounding_1_1 = GroundingDetector()
detect_misinterpretation_1_2 = MisinterpretationDetector()
detect_fabricated_source_1_3 = FabricatedSourceDetector()