import asyncio
import re
import json
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from config import (
    DebunkFinding, MCPInput, RiskLevel, DetectorCategory,
    get_detector_config, get_prompt_template, get_rule_patterns,
    get_risk_scoring_config, DetectorConfig
)
from llm_integration import tongyi_llm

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
        self.config: DetectorConfig = get_detector_config(detector_id)
        self.detector_type = DetectorType.CODE_DRIVEN  # 默认类型，子类可覆盖
        
        # 从配置中提取检测器名称和类别
        detector_parts = detector_id.split('.')
        self.category = DetectorCategory(detector_parts[0])
        self.detector_name = self.config.name or f"{detector_parts[0]}.{detector_parts[1]}"
    
    async def __call__(self, payload: MCPInput) -> List[DebunkFinding]:
        """使检测器可调用"""
        return await self.detect(payload)
    
    async def detect(self, payload: MCPInput) -> List[DebunkFinding]:
        """
        检测主入口 - 包含完整的生命周期管理
        """
        if not self.should_run(payload):
            return []
        
        context = DetectionContext(
            payload=payload,
            start_time=asyncio.get_event_loop().time(),
            detector_type=self.detector_type
        )
        
        try:
            # 执行检测
            findings = await self._execute_detection(payload, context)
            
            # 应用置信度阈值过滤
            findings = [f for f in findings if f.confidence >= self.config.confidence_threshold]
            
            execution_time = asyncio.get_event_loop().time() - context.start_time
            if execution_time > 1.0:  # 记录慢检测器
                print(f"⚠️ 检测器 {self.detector_id} 执行较慢: {execution_time:.2f}s")
            
            return findings
            
        except asyncio.TimeoutError:
            print(f"⏰ 检测器 {self.detector_id} 执行超时")
            return self._create_timeout_finding()
        except Exception as e:
            print(f"❌ 检测器 {self.detector_id} 执行异常: {e}")
            return self._create_error_finding(str(e))
    
    async def _execute_detection(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        """执行具体的检测逻辑"""
        if self.detector_type == DetectorType.CODE_DRIVEN:
            return await self._execute_code_driven(payload, context)
        elif self.detector_type == DetectorType.AI_DRIVEN:
            return await self._execute_ai_driven(payload, context)
        elif self.detector_type == DetectorType.HYBRID:
            return await self._execute_hybrid(payload, context)
        else:
            return await self._detect_implementation(payload, context)
    
    async def _execute_code_driven(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        """执行代码驱动检测"""
        return await self._detect_implementation(payload, context)
    
    async def _execute_ai_driven(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        """执行AI驱动检测"""
        return await self._detect_implementation(payload, context)
    
    async def _execute_hybrid(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        """执行混合检测"""
        return await self._detect_implementation(payload, context)
    
    @abstractmethod
    async def _detect_implementation(self, payload: MCPInput, context: DetectionContext) -> List[DebunkFinding]:
        """具体的检测实现 - 子类必须实现"""
        pass
    
    def should_run(self, payload: MCPInput) -> bool:
        """判断检测器是否应该运行"""
        if not self.config.enabled:
            return False
        
        # 检查运行前提条件
        return self._check_prerequisites(payload)
    
    def _check_prerequisites(self, payload: MCPInput) -> bool:
        """检查运行前提条件"""
        prerequisites = self._get_prerequisites()
        
        for condition, checker in prerequisites.items():
            if not checker(payload):
                return False
                
        return True
    
    def _get_prerequisites(self) -> Dict[str, callable]:
        """获取运行前提条件 - 子类可重写"""
        return {
            "has_answer": lambda p: len(p.original_answer.strip()) > 0
        }
    
    def _create_timeout_finding(self) -> List[DebunkFinding]:
        """创建超时发现"""
        return [self.create_finding(
            risk_level=RiskLevel.INFO,
            summary="检测器执行超时",
            evidence="",
            suggestion="请重试或调整检测器配置",
            confidence=0.1
        )]
    
    def _create_error_finding(self, error_msg: str) -> List[DebunkFinding]:
        """创建错误发现"""
        return [self.create_finding(
            risk_level=RiskLevel.INFO,
            summary=f"检测器执行异常: {error_msg}",
            evidence="",
            suggestion="请检查检测器配置",
            confidence=0.1
        )]
    
    # LLM 辅助方法
    async def call_llm_with_prompt(self, prompt_name: str, context_vars: Dict[str, Any]) -> Dict[str, Any]:
        """使用预定义提示词调用LLM"""
        prompt_template = get_prompt_template(prompt_name)
        if not prompt_template:
            print(f"⚠️ 提示词模板 {prompt_name} 不存在")
            return {}
            
        prompt = prompt_template.format(**context_vars)
        
        result = await tongyi_llm.call_llm_with_json_response(prompt)
        
        if result.get("success") and "parsed_json" in result:
            return result["parsed_json"]
        else:
            print(f"❌ LLM调用失败: {result.get('error', '未知错误')}")
            return {}
    
    # 规则匹配辅助方法
    def match_rule_patterns(self, text: str, rule_category: str) -> List[Dict[str, Any]]:
        """匹配规则模式"""
        patterns = get_rule_patterns(rule_category)
        matches = []
        
        for pattern_config in patterns:
            flags = 0 if pattern_config.case_sensitive else re.IGNORECASE
            try:
                regex = re.compile(pattern_config.pattern, flags)
                for match in regex.finditer(text):
                    matches.append({
                        "pattern": pattern_config.pattern,
                        "match": match.group(),
                        "position": match.span(),
                        "risk_level": pattern_config.risk_level,
                        "description": pattern_config.description
                    })
            except re.error as e:
                print(f"⚠️ 无效的正则表达式 {pattern_config.pattern}: {e}")
        
        return matches
    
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
            risk_level=risk_level,
            detector_id=self.detector_id,
            detector_name=self.detector_name,
            category=self.category,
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