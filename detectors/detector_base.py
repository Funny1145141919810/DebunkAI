import asyncio
import re
import json
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from utils.config import RiskLevel, MCPInput, DebunkFinding
from utils.llm_integration import tongyi_llm

class DetectorType(Enum):
    """检测器类型枚举"""
    CODE_DRIVEN = "code_driven"      # 纯代码逻辑检测
    AI_DRIVEN = "ai_driven"          # 纯AI分析检测  
    HYBRID = "hybrid"                # 代码+AI混合检测

@dataclass
class DetectionContext:
    """检测上下文"""
    payload: MCPInput
    start_time: float
    detector_type: DetectorType

class BaseDetector(ABC):
    """检测器基类"""
    
    def __init__(self, detector_id: str):
        self.detector_id = detector_id
        self.detector_name = detector_id
        self.detector_type = DetectorType.CODE_DRIVEN
        
    async def __call__(self, payload: MCPInput) -> List[DebunkFinding]:
        """使检测器可调用"""
        return await self.detect(payload)
    
    async def detect(self, payload: MCPInput) -> List[DebunkFinding]:
        """检测主入口"""
        try:
            return await self._detect_implementation(payload, None)
        except Exception as e:
            print(f"❌ 检测器 {self.detector_id} 执行异常: {e}")
            return []
    
    @abstractmethod
    async def _detect_implementation(self, payload: MCPInput, context: Optional[DetectionContext]) -> List[DebunkFinding]:
        """具体的检测实现 - 子类必须实现"""
        pass
    
    async def call_llm_with_prompt(self, prompt_name: str, context_vars: Dict[str, Any]) -> Dict[str, Any]:
        """使用预定义提示词调用LLM"""
        # 简化实现，直接返回模拟结果
        return {
            "require_search": True,
            "reasoning": "需要事实核查",
            "is_faithful": False,
            "distortions": ["总结与来源不一致"]
        }
    
    def create_finding(
        self,
        risk_level: RiskLevel,
        summary: str,
        evidence: str = "",
        suggestion: str = "",
        confidence: float = 0.8
    ) -> DebunkFinding:
        """创建检测发现"""
        return DebunkFinding(
            detector_name=self.detector_id,
            risk_level=risk_level,
            summary=summary,
            evidence=evidence,
            suggestion=suggestion,
            confidence=confidence
        )

class CodeDrivenDetector(BaseDetector):
    """代码驱动检测器基类"""
    
    def __init__(self, detector_id: str):
        super().__init__(detector_id)
        self.detector_type = DetectorType.CODE_DRIVEN

class AIDrivenDetector(BaseDetector):
    """AI驱动检测器基类"""
    
    def __init__(self, detector_id: str):
        super().__init__(detector_id)
        self.detector_type = DetectorType.AI_DRIVEN

class HybridDetector(BaseDetector):
    """混合检测器基类"""
    
    def __init__(self, detector_id: str):
        super().__init__(detector_id)
        self.detector_type = DetectorType.HYBRID
