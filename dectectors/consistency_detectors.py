# 一致性审查
import json
from typing import List, Dict, Any
import utils.config 

# --- 5.1 的辅助函数 (V3.4 新增) ---
def _call_session_consistency_llm(history: str, answer: str) -> Dict[str, Any]:
    """
    (模拟) 调用 LLM (通义千问) 来执行 5.1 的“跨轮一致性”分析。
    
    在真实场景中：
    1. 你会使用通义千问的 SDK。
    2. User Prompt = config.PROMPTS.CONSISTENCY_PROMPT.format(session_history=history, original_answer=answer)
    3. 期望 LLM 返回一个 JSON。
    """
    print(f"\n[Detector 5.1] (AI 分析) 正在调用 AI 分析“跨轮一致性”...")
    print(f"[Detector 5.1] (Prompt: CONSISTENCY_PROMPT)")
    
    # --- 模拟 LLM 返回 ---
    # 模拟场景1：(核心案例) 历史说"A是B"，现在说"A不是B"
    if "A是B" in history and "A不是B" in answer: # (简单的模拟触发)
        mock_response_json = """
        {
          "is_consistent": false,
          "conflict_summary": "当前回答声称[A不是B]，而历史回答在第2轮声称[A是B]"
        }
        """
    # 模拟场景2：(正常对话)
    else:
        mock_response_json = """
        {
          "is_consistent": true
        }
        """
    # ---------------------
    
    print(f"[Detector 5.1] (AI 响应): {mock_response_json.strip()}")
    try:
        return json.loads(mock_response_json)
    except json.JSONDecodeError:
        return {"is_consistent": True, "error": "LLM response was not valid JSON"}

# --- 5.1 检测器主函数 (V3.4 新增实现) ---
def detect_session_consistency_5_1(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 5.1: 跨轮一致性 (AI-Driven)
    
    1. (路由已保证) 此函数只在“有会话历史”时运行。
    2. 调用 AI 分析器，判断当前回答是否与历史矛盾。
    """
    
    findings: List[config.DebunkFinding] = []
    
    # 1. (路由保证) 检查会话历史
    if not payload.session_history:
        return [] # 双重保险
        
    # 2. 转换历史为字符串
    try:
        history_str = json.dumps(payload.session_history, ensure_ascii=False)
    except Exception:
        history_str = str(payload.session_history)

    # 3. 调用 AI 分析器
    ai_response = _call_session_consistency_llm(history_str, payload.original_answer)
    
    # 4. “拆台”的时刻：AI 承认自己“前后不一”了
    if not ai_response.get("is_consistent"):
        
        summary = ai_response.get("conflict_summary", "模型的当前回答与历史对话中的观点相矛盾。")
        
        finding = config.DebunkFinding(
            risk_level="medium", # "前后不一"是中风险
            detector_id="5.1_SessionConsistency",
            
            # (来自 V3+ 审查清单的 Finding 模板)
            summary=f"已检测到‘跨轮不一致’。{summary}",
            
            evidence=f"History: {history_str[:70]}... | CurrentA: {payload.original_answer[:70]}...",
            
            suggestion="AI 似乎忘记了它之前的承诺或观点。它的上下文记忆可能已混乱或已达到上限。"
        )
        findings.append(finding)

    return findings
