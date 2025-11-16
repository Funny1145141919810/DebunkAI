# [file name]: config.py
import os
import yaml
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any
from enum import Enum

class RiskLevel(str, Enum):
    """风险等级枚举"""
    LOW = "low"
    MEDIUM = "medium" 
    HIGH = "high"
    INFO = "info"

class DetectorCategory(str, Enum):
    """检测器类别枚举"""
    FACTUALITY = "factuality"
    LOGIC = "logic"
    BIAS = "bias"
    TASK = "task"
    CONSISTENCY = "consistency"
    CONFIDENCE = "confidence"
    POLICY = "policy"

class DebunkFinding(BaseModel):
    """检测发现模型"""
    risk_level: RiskLevel = Field(..., description="风险等级")
    detector_id: str = Field(..., description="检测器ID，格式: 类别.编号.名称")
    detector_name: str = Field(..., description="检测器中文名称")
    category: DetectorCategory = Field(..., description="检测器类别")
    summary: str = Field(..., description="问题技术性总结")
    evidence: str = Field(default="", description="文本证据")
    suggestion: str = Field(default="", description="用户建议")
    confidence: float = Field(default=0.8, ge=0.0, le=1.0, description="检测置信度")

    class Config:
        use_enum_values = True

class MCPInput(BaseModel):
    """输入数据模型"""
    user_query: str = Field(..., description="用户原始查询")
    original_answer: str = Field(..., description="AI原始回答")
    session_history: Optional[List[Dict[str, str]]] = Field(
        default=None, description="会话历史"
    )
    tool_call_results: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="工具调用结果"
    )

class DebunkAIResponse(BaseModel):
    """DebunkAI响应模型"""
    executive_summary: str = Field(..., description="执行摘要")
    commentary: str = Field(..., description="冷面吐槽")
    overall_risk: RiskLevel = Field(..., description="总体风险等级")
    findings: List[DebunkFinding] = Field(..., description="详细发现列表")

class MCPOutput(BaseModel):
    """输出数据模型"""
    original_answer: str = Field(..., description="原始回答")
    debunk_ai: DebunkAIResponse = Field(..., description="DebunkAI分析结果")

class RulePattern(BaseModel):
    """规则模式模型"""
    pattern: str
    case_sensitive: bool = False
    description: str = ""
    risk_level: RiskLevel = RiskLevel.LOW

class DetectorConfig(BaseModel):
    """检测器配置模型"""
    enabled: bool = True
    priority: int = 1
    cost_level: Literal["low", "medium", "high"] = "low"
    timeout: int = 30
    confidence_threshold: float = 0.7
    name: str = ""

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: str = "config"):
        self.config_path = config_path
        self._configs = {}
        self._load_configs()
    
    def _load_configs(self):
        """加载所有配置文件"""
        config_files = {
            "detectors": "detectors.yaml",
            "prompts": "prompts.yaml", 
            "rules": "rules.yaml",
            "risk_scoring": "risk_scoring.yaml"
        }
        
        for config_name, filename in config_files.items():
            file_path = os.path.join(self.config_path, filename)
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    self._configs[config_name] = yaml.safe_load(f)
            else:
                print(f"警告: 配置文件 {file_path} 不存在")
                self._configs[config_name] = {}
    
    def get_detector_config(self, detector_id: str) -> DetectorConfig:
        """获取检测器配置"""
        detectors_config = self._configs.get("detectors", {})
        config_data = detectors_config.get(detector_id, {})
        return DetectorConfig(**config_data)
    
    def get_prompt_template(self, template_name: str) -> str:
        """获取提示词模板"""
        prompts_config = self._configs.get("prompts", {})
        template_data = prompts_config.get(template_name, {})
        return template_data.get("template", "")
    
    def get_rule_patterns(self, rule_category: str) -> List[RulePattern]:
        """获取规则模式"""
        rules_config = self._configs.get("rules", {})
        patterns_data = rules_config.get(rule_category, [])
        return [RulePattern(**pattern) for pattern in patterns_data]
    
    def get_risk_scoring_config(self) -> Dict[str, Any]:
        """获取风险评分配置"""
        return self._configs.get("risk_scoring", {})

# 全局配置实例
config_manager = ConfigManager()

# 快捷访问函数
def get_detector_config(detector_id: str) -> DetectorConfig:
    return config_manager.get_detector_config(detector_id)

def get_prompt_template(template_name: str) -> str:
    return config_manager.get_prompt_template(template_name)

def get_rule_patterns(rule_category: str) -> List[RulePattern]:
    return config_manager.get_rule_patterns(rule_category)

def get_risk_scoring_config() -> Dict[str, Any]:
    return config_manager.get_risk_scoring_config()