"""
配置管理工具
负责加载和管理所有配置文件
"""

import os
import yaml
from typing import Dict, Any, Optional, List
from enum import Enum


class RiskLevel(Enum):
    """风险等级枚举"""
    MINIMAL = "minimal"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MCPInput:
    """MCP输入数据结构"""
    
    def __init__(self, user_query: str, original_answer: str, tool_call_results: List[Dict[str, Any]] = None):
        self.user_query = user_query
        self.original_answer = original_answer
        self.tool_call_results = tool_call_results or []


class DebunkFinding:
    """检测结果数据结构"""
    
    def __init__(self, detector_name: str, risk_level: RiskLevel, summary: str, 
                 evidence: str = "", suggestion: str = "", confidence: float = 0.5):
        self.detector_name = detector_name
        self.risk_level = risk_level
        self.summary = summary
        self.evidence = evidence
        self.suggestion = suggestion
        self.confidence = confidence
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "detector_name": self.detector_name,
            "risk_level": self.risk_level.value,
            "summary": self.summary,
            "evidence": self.evidence,
            "suggestion": self.suggestion,
            "confidence": self.confidence
        }


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir
        self._configs = {}
    
    def load_config(self, filename: str) -> Dict[str, Any]:
        """加载配置文件"""
        filepath = os.path.join(self.config_dir, filename)
        
        if filename in self._configs:
            return self._configs[filename]
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self._configs[filename] = config
                return config
        except FileNotFoundError:
            print(f"配置文件未找到: {filepath}")
            return {}
        except yaml.YAMLError as e:
            print(f"配置文件格式错误: {filepath} - {e}")
            return {}
    
    def get_detectors_config(self) -> Dict[str, Any]:
        """获取检测器配置"""
        return self.load_config("detectors.yaml")
    
    def get_prompts_config(self) -> Dict[str, Any]:
        """获取提示词配置"""
        return self.load_config("prompts.yaml")
    
    def get_rules_config(self) -> Dict[str, Any]:
        """获取规则配置"""
        return self.load_config("rules.yaml")
    
    def get_risk_scoring_config(self) -> Dict[str, Any]:
        """获取风险评分配置"""
        return self.load_config("risk_scoring.yaml")
    
    def reload_config(self, filename: str) -> None:
        """重新加载配置文件"""
        if filename in self._configs:
            del self._configs[filename]
    
    def reload_all(self) -> None:
        """重新加载所有配置"""
        self._configs.clear()
    
    def get_detector_weight(self, detector_name: str) -> float:
        """获取检测器权重"""
        config = self.get_detectors_config()
        detectors = config.get("detectors", [])
        
        for detector in detectors:
            if detector.get("name") == detector_name:
                return detector.get("weight", 0.1)
        
        return 0.1
    
    def is_detector_enabled(self, detector_name: str) -> bool:
        """检查检测器是否启用"""
        config = self.get_detectors_config()
        detectors = config.get("detectors", [])
        
        for detector in detectors:
            if detector.get("name") == detector_name:
                return detector.get("enabled", True)
        
        return False
