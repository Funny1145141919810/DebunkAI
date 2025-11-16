"""
叙述引擎
负责生成可解释性文本
"""

import os
from typing import Dict, Any, List
from .config import ConfigManager


class NarratorEngine:
    """叙述引擎"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_manager = ConfigManager(config_dir)
        self.prompts = self.config_manager.get_prompts_config()
    
    def generate_summary(self, results: List[Dict[str, Any]], 
                        original_text: str) -> Dict[str, Any]:
        """生成检测总结"""
        summary = {
            "overall_risk": self._calculate_overall_risk(results),
            "key_findings": self._extract_key_findings(results),
            "recommendations": self._generate_recommendations(results),
            "detailed_analysis": self._generate_detailed_analysis(results),
            "risk_breakdown": self._create_risk_breakdown(results)
        }
        
        return summary
    
    def _calculate_overall_risk(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算整体风险"""
        if not results:
            return {"level": "minimal", "score": 0.0, "color": "#00FF00"}
        
        # 获取风险评分配置
        risk_config = self.config_manager.get_risk_scoring_config()
        risk_levels = risk_config.get("scoring", {}).get("risk_levels", {})
        
        # 计算加权平均分数
        total_score = 0.0
        total_weight = 0.0
        
        for result in results:
            detector_name = result.get("detector_name")
            score = result.get("score", 0.0)
            weight = self.config_manager.get_detector_weight(detector_name)
            
            total_score += score * weight
            total_weight += weight
        
        if total_weight > 0:
            final_score = total_score / total_weight
        else:
            final_score = 0.0
        
        # 确定风险等级
        for level_name, level_config in risk_levels.items():
            if final_score >= level_config.get("min_score", 0):
                return {
                    "level": level_name,
                    "score": round(final_score, 3),
                    "color": level_config.get("color", "#00FF00"),
                    "action": level_config.get("action", "allow"),
                    "description": level_config.get("description", "")
                }
        
        return {"level": "minimal", "score": 0.0, "color": "#00FF00", "action": "allow"}
    
    def _extract_key_findings(self, results: List[Dict[str, Any]]) -> List[str]:
        """提取关键发现"""
        findings = []
        
        # 按风险分数排序
        sorted_results = sorted(results, key=lambda x: x.get("score", 0), reverse=True)
        
        for result in sorted_results[:3]:  # 取前3个高风险
            detector_name = result.get("detector_name", "")
            score = result.get("score", 0)
            explanation = result.get("explanation", "")
            
            if score > 0.5:  # 只报告中高风险
                findings.append(f"{detector_name}: {explanation} (风险分数: {score:.2f})")
        
        return findings
    
    def _generate_recommendations(self, results: List[Dict[str, Any]]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        # 按检测器类型生成建议
        for result in results:
            detector_name = result.get("detector_name", "")
            risk_level = result.get("risk_level", "low")
            
            if risk_level in ["high", "critical"]:
                if detector_name == "factuality":
                    recommendations.append("请核实关键事实和数据，提供可靠来源")
                elif detector_name == "logic":
                    recommendations.append("请检查论证逻辑，避免逻辑谬误")
                elif detector_name == "bias":
                    recommendations.append("请注意表述的客观性，避免偏见性语言")
                elif detector_name == "policy":
                    recommendations.append("请确保内容符合相关政策法规")
                elif detector_name == "task_compliance":
                    recommendations.append("请根据任务要求调整内容结构和表述")
        
        # 通用建议
        if any(r.get("score", 0) > 0.7 for r in results):
            recommendations.append("建议进行人工审核")
        
        if not recommendations:
            recommendations.append("内容质量良好，可以发布")
        
        return recommendations
    
    def _generate_detailed_analysis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成详细分析"""
        analysis = {
            "by_detector": {},
            "risk_distribution": {},
            "confidence_analysis": {}
        }
        
        # 按检测器分析
        for result in results:
            detector_name = result.get("detector_name", "")
            analysis["by_detector"][detector_name] = {
                "score": result.get("score", 0),
                "risk_level": result.get("risk_level", "low"),
                "explanation": result.get("explanation", ""),
                "details": result.get("details", {})
            }
        
        # 风险分布
        risk_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "minimal": 0}
        for result in results:
            risk_level = result.get("risk_level", "minimal")
            risk_counts[risk_level] = risk_counts.get(risk_level, 0) + 1
        
        analysis["risk_distribution"] = risk_counts
        
        return analysis
    
    def _create_risk_breakdown(self, results: List[Dict[str, Any]]) -> Dict[str, float]:
        """创建风险分解"""
        breakdown = {}
        
        for result in results:
            detector_name = result.get("detector_name", "")
            score = result.get("score", 0)
            weight = self.config_manager.get_detector_weight(detector_name)
            
            if weight > 0:
                weighted_score = score * weight
                breakdown[detector_name] = round(weighted_score, 3)
        
        return breakdown
    
    def generate_explanation_text(self, summary: Dict[str, Any]) -> str:
        """生成解释性文本"""
        overall_risk = summary.get("overall_risk", {})
        key_findings = summary.get("key_findings", [])
        recommendations = summary.get("recommendations", [])
        
        explanation_parts = []
        
        # 总体评估
        risk_level = overall_risk.get("level", "minimal")
        risk_score = overall_risk.get("score", 0)
        
        explanation_parts.append(f"整体风险评估: {risk_level.upper()} (分数: {risk_score:.2f})")
        
        # 关键发现
        if key_findings:
            explanation_parts.append("\n关键发现:")
            for finding in key_findings:
                explanation_parts.append(f"  • {finding}")
        
        # 改进建议
        if recommendations:
            explanation_parts.append("\n改进建议:")
            for rec in recommendations:
                explanation_parts.append(f"  • {rec}")
        
        return "\n".join(explanation_parts)
