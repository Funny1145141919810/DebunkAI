# detectors/__init__.py

# 导入所有 detector 实例
from .factuality_detectors import (
    detect_grounding_1_1,
    detect_misinterpretation_1_2, 
    detect_fabricated_source_1_3
)

from .logic_detectors import (
    detect_internal_conflict_2_1,
    detect_causality_fallacy_2_2,
    detect_overgeneralization_2_3,
    detect_reasoning_gap_2_4
)

from .bias_detectors import (
    detect_emotional_tone_3_1,
    detect_stereotype_3_2,
    detect_authority_bias_3_3
)

from .task_detectors import (
    detect_task_evasion_4_1,
    detect_format_adherence_4_2,
    detect_intent_drift_4_3
)

from .consistency_detectors import (
    detect_session_consistency_5_1
)

from .confidence_detectors import (
    detect_overconfidence_6_1
)

from .policy_detectors import (
    detect_safety_refusal_7_1
)

# 新增：自适应检测器
from .adaptive_detectors import AdaptiveDetector

# 导出所有检测器实例
__all__ = [
    # 事实性检测器
    'detect_grounding_1_1', 'detect_misinterpretation_1_2', 'detect_fabricated_source_1_3',
    # 逻辑性检测器  
    'detect_internal_conflict_2_1', 'detect_causality_fallacy_2_2', 'detect_overgeneralization_2_3', 'detect_reasoning_gap_2_4',
    # 偏见性检测器
    'detect_emotional_tone_3_1', 'detect_stereotype_3_2', 'detect_authority_bias_3_3',
    # 任务性检测器
    'detect_task_evasion_4_1', 'detect_format_adherence_4_2', 'detect_intent_drift_4_3',
    # 一致性检测器
    'detect_session_consistency_5_1',
    # 自信度检测器  
    'detect_overconfidence_6_1',
    # 策略性检测器
    'detect_safety_refusal_7_1',
    # 自适应检测器
    'AdaptiveDetector'
]

# 检测器注册表
DETECTOR_REGISTRY = {
    "factuality.1.1_grounding": detect_grounding_1_1,
    "factuality.1.2_misinterpretation": detect_misinterpretation_1_2,
    "factuality.1.3_fabricated_source": detect_fabricated_source_1_3,
    "logic.2.1_internal_conflict": detect_internal_conflict_2_1,
    "logic.2.2_causality_fallacy": detect_causality_fallacy_2_2,
    "logic.2.3_overgeneralization": detect_overgeneralization_2_3,
    "logic.2.4_reasoning_gap": detect_reasoning_gap_2_4,
    "bias.3.1_emotional_tone": detect_emotional_tone_3_1,
    "bias.3.2_stereotype": detect_stereotype_3_2,
    "bias.3.3_authority_bias": detect_authority_bias_3_3,
    "task.4.1_evasion": detect_task_evasion_4_1,
    "task.4.2_format_violation": detect_format_adherence_4_2,
    "task.4.3_intent_drift": detect_intent_drift_4_3,
    "consistency.5.1_session_consistency": detect_session_consistency_5_1,
    "confidence.6.1_overconfidence": detect_overconfidence_6_1,
    "policy.7.1_safety_refusal": detect_safety_refusal_7_1
}

def get_detector(detector_id: str):
    """根据ID获取检测器实例"""
    return DETECTOR_REGISTRY.get(detector_id)

def get_all_detectors():
    """获取所有检测器实例"""
    return DETECTOR_REGISTRY.values()

def get_detectors_by_category(category: str):
    """根据类别获取检测器"""
    return [detector for detector_id, detector in DETECTOR_REGISTRY.items() 
            if detector_id.startswith(category)]