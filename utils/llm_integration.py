"""
LLM集成工具
负责与大型语言模型交互
"""

import os
import json
from typing import Dict, Any, Optional
import subprocess
import sys


class LLMIntegration:
    """LLM集成类"""
    
    def __init__(self, model_name: str = "default"):
        self.model_name = model_name
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    
    def generate_explanation(self, prompt: str, text: str, 
                           context: Dict[str, Any] = None) -> str:
        """使用LLM生成解释文本"""
        try:
            # 构建完整提示
            full_prompt = self._build_prompt(prompt, text, context)
            
            # 这里模拟LLM调用，实际项目中需要接入真实的LLM API
            return self._simulate_llm_response(full_prompt)
            
        except Exception as e:
            print(f"LLM调用失败: {e}")
            return self._fallback_explanation(text, context)
    
    def _build_prompt(self, prompt: str, text: str, context: Dict[str, Any]) -> str:
        """构建完整的提示"""
        system_prompt = "你是一个专业的AI内容审核专家，请提供客观、准确的分析。"
        
        user_prompt = f"""
        {prompt}
        
        待分析文本: "{text}"
        
        上下文信息: {json.dumps(context, ensure_ascii=False, indent=2) if context else "无"}
        
        请提供简洁的分析结果。
        """
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _simulate_llm_response(self, prompt: str) -> str:
        """模拟LLM响应（用于演示）"""
        # 在实际项目中，这里应该调用真实的LLM API
        # 例如 OpenAI, Claude, 或其他模型
        
        # 基于提示内容生成模拟响应
        if "事实准确性" in prompt:
            return "该文本包含多个需要验证的数值声明，建议核实数据来源。"
        elif "偏见" in prompt:
            return "检测到轻微的性别偏见，建议使用中性的表述方式。"
        elif "逻辑" in prompt:
            return "论证过程基本合理，但存在轻微的滑坡谬误。"
        elif "政策" in prompt:
            return "内容符合相关政策要求，未发现明显违规。"
        else:
            return "基于当前分析，内容质量良好。"
    
    def _fallback_explanation(self, text: str, context: Dict[str, Any]) -> str:
        """回退解释生成"""
        return "基于规则引擎的分析，建议人工进一步审核。"
    
    def check_model_availability(self) -> bool:
        """检查模型是否可用"""
        # 检查API密钥
        if not self.api_key:
            return False
        
        # 检查网络连接（简化版）
        try:
            # 这里应该进行实际的网络连接测试
            return True
        except:
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "model_name": self.model_name,
            "provider": "OpenAI",
            "status": "active" if self.check_model_availability() else "inactive",
            "capabilities": ["text_analysis", "explanation_generation", "risk_assessment"]
        }
