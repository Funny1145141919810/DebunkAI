#!/usr/bin/env python3
"""
DebunkAI-MCP 主入口
提供统一的检测接口
"""

import os
import sys
import json
import argparse
import time
from typing import Dict, Any, List, Optional
import yaml

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from detectors.detector_base import DetectorResult
from detectors.factuality_detectors import FactualityDetector
from detectors.logic_detectors import LogicDetector
from detectors.bias_detectors import BiasDetector
from detectors.task_detectors import TaskComplianceDetector
from detectors.consistency_detectors import ConsistencyDetector
from detectors.confidence_detectors import ConfidenceDetector
from detectors.policy_detectors import PolicyDetector
from utils.config import ConfigManager
from utils.narrator_engine import NarratorEngine
from utils.llm_integration import LLMIntegration


class DebunkAIMCP:
    """DebunkAI-MCP主类"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_manager = ConfigManager(config_dir)
        self.narrator_engine = NarratorEngine(config_dir)
        self.llm_integration = LLMIntegration()
        
        # 初始化检测器
        self.detectors = {
            "factuality": FactualityDetector(config_dir),
            "logic": LogicDetector(config_dir),
            "bias": BiasDetector(config_dir),
            "task_compliance": TaskComplianceDetector(config_dir),
            "consistency": ConsistencyDetector(config_dir),
            "confidence": ConfidenceDetector(config_dir),
            "policy": PolicyDetector(config_dir)
        }
    
    def detect(self, text: str, context: Dict[str, Any] = None, 
               requested_detectors: List[str] = None) -> Dict[str, Any]:
        """执行内容检测"""
        start_time = time.time()
        
        # 确定要使用的检测器
        if requested_detectors:
            active_detectors = [d for d in requested_detectors if d in self.detectors]
        else:
            active_detectors = [
                name for name, detector in self.detectors.items()
                if self.config_manager.is_detector_enabled(name)
            ]
        
        # 执行检测
        results = []
        for detector_name in active_detectors:
            if detector_name in self.detectors:
                detector = self.detectors[detector_name]
                try:
                    result = detector.detect(text, context)
                    results.append(result.to_dict())
                except Exception as e:
                    print(f"检测器 {detector_name} 执行失败: {e}")
                    continue
        
        # 生成总结
        summary = self.narrator_engine.generate_summary(results, text)
        
        # 添加LLM解释（如果可用）
        if self.llm_integration.check_model_availability():
            llm_explanation = self.llm_integration.generate_explanation(
                "请分析以下检测结果并提供专业建议",
                text,
                {"results": results, "summary": summary}
            )
            summary["llm_explanation"] = llm_explanation
        
        processing_time = time.time() - start_time
        
        return {
            "results": results,
            "summary": summary,
            "processing_time": round(processing_time, 3),
            "detectors_used": active_detectors,
            "original_text": text,
            "context": context or {}
        }
    
    def get_detector_info(self) -> List[Dict[str, Any]]:
        """获取检测器信息"""
        info = []
        
        for name, detector in self.detectors.items():
            config = self.config_manager.get_detectors_config()
            detectors_config = config.get("detectors", [])
            
            detector_config = next(
                (d for d in detectors_config if d.get("name") == name),
                {}
            )
            
            info.append({
                "name": name,
                "enabled": self.config_manager.is_detector_enabled(name),
                "weight": self.config_manager.get_detector_weight(name),
                "description": detector_config.get("description", ""),
                "category": detector_config.get("category", "general")
            })
        
        return info
    
    def reload_config(self) -> None:
        """重新加载配置"""
        self.config_manager.reload_all()


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='DebunkAI-MCP 内容检测工具')
    parser.add_argument('--text', type=str, help='待检测文本')
    parser.add_argument('--file', type=str, help='从文件读取文本')
    parser.add_argument('--detectors', type=str, help='指定检测器（JSON格式）')
    parser.add_argument('--context', type=str, help='上下文信息（JSON格式）')
    parser.add_argument('--format', choices=['json', 'text', 'table'], 
                       default='text', help='输出格式')
    parser.add_argument('--config-dir', type=str, default='config', 
                       help='配置目录路径')
    
    args = parser.parse_args()
    
    # 获取文本
    text = ""
    if args.text:
        text = args.text
    elif args.file:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as e:
            print(f"读取文件失败: {e}")
            sys.exit(1)
    else:
        print("请提供 --text 或 --file 参数")
        sys.exit(1)
    
    # 解析参数
    requested_detectors = None
    if args.detectors:
        try:
            requested_detectors = json.loads(args.detectors)
        except json.JSONDecodeError:
            print("检测器参数格式错误")
            sys.exit(1)
    
    context = {}
    if args.context:
        try:
            context = json.loads(args.context)
        except json.JSONDecodeError:
            print("上下文参数格式错误")
            sys.exit(1)
    
    # 执行检测
    detector = DebunkAIMCP(args.config_dir)
    result = detector.detect(text, context, requested_detectors)
    
    # 输出结果
    if args.format == 'json':
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.format == 'table':
        print_detection_table(result)
    else:
        print_detection_text(result)


def print_detection_text(result: Dict[str, Any]):
    """以文本格式输出检测结果"""
    print("\n" + "="*60)
    print("🔍 DebunkAI-MCP 检测结果")
    print("="*60)
    
    summary = result.get("summary", {})
    overall_risk = summary.get("overall_risk", {})
    
    print(f"\n📊 整体风险: {overall_risk.get('level', 'unknown').upper()}")
    print(f"🎯 风险分数: {overall_risk.get('score', 0):.3f}")
    print(f"⏱️  处理时间: {result.get('processing_time', 0):.3f}秒")
    
    print("\n📋 检测详情:")
    for detector_result in result.get("results", []):
        name = detector_result.get("detector_name", "unknown")
        score = detector_result.get("score", 0)
        level = detector_result.get("risk_level", "low")
        explanation = detector_result.get("explanation", "")
        
        # 使用颜色
        color_map = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢",
            "minimal": "✅"
        }
        
        icon = color_map.get(level, "⚪")
        print(f"  {icon} {name}: {score:.3f} - {explanation}")
    
    print("\n💡 改进建议:")
    for rec in summary.get("recommendations", []):
        print(f"  • {rec}")
    
    if "llm_explanation" in summary:
        print(f"\n🤖 AI分析: {summary['llm_explanation']}")


def print_detection_table(result: Dict[str, Any]):
    """以表格格式输出检测结果"""
    from tabulate import tabulate
    
    print("\n🔍 DebunkAI-MCP 检测结果")
    
    # 检测器结果表格
    headers = ["检测器", "风险分数", "风险等级", "说明"]
    rows = []
    
    for detector_result in result.get("results", []):
        name = detector_result.get("detector_name", "unknown")
        score = detector_result.get("score", 0)
        level = detector_result.get("risk_level", "low")
        explanation = detector_result.get("explanation", "")
        
        rows.append([name, f"{score:.3f}", level.upper(), explanation])
    
    print(tabulate(rows, headers=headers, tablefmt="grid"))
    
    # 总结信息
    summary = result.get("summary", {})
    overall_risk = summary.get("overall_risk", {})
    
    print(f"\n整体风险: {overall_risk.get('level', 'unknown').upper()} ({overall_risk.get('score', 0):.3f})")
    print(f"处理时间: {result.get('processing_time', 0):.3f}秒")


if __name__ == "__main__":
    main()
