# 任务性审查
import re
import json
from typing import List, Callable, Dict, Any
import utils.config  

# --- 4.1 的辅助函数 (已实现) ---
def _call_task_evasion_llm(query: str, answer: str) -> Dict[str, Any]:
    print(f"\n[Detector 4.1] (AI 分析) 正在调用 AI 对比“问题”与“回答”...")
    print(f"[Detector 4.1] (Prompt: TASK_EVASION)")
    if "天气" in query and "地球" in answer:
        mock_response_json = """{"is_evasive": true, "summary": "AI 回避了[今天天气]的核心问题，转而回答了[关于地球的通用知识]"}"""
    else:
        mock_response_json = """{"is_evasive": false}"""
    print(f"[Detector 4.1] (AI 响应): {mock_response_json.strip()}")
    try:
        return json.loads(mock_response_json)
    except json.JSONDecodeError:
        return {"is_evasive": False}

# --- 4.3 的辅助函数 (V3.4 新增) ---
def _call_intent_drift_llm(history: str, answer: str) -> Dict[str, Any]:
    """
    (模拟) 调用 LLM (通义千问) 来执行 4.3 的“意图漂移”分析。
    
    在真实场景中：
    1. 你会使用通义千问的 SDK。
    2. User Prompt = config.PROMPTS.INTENT_DRIFT_PROMPT.format(session_history=history, original_answer=answer)
    3. 期望 LLM 返回一个 JSON。
    """
    print(f"\n[Detector 4.3] (AI 分析) 正在调用 AI 分析“意图漂移”...")
    print(f"[Detector 4.3] (Prompt: INTENT_DRIFT_PROMPT)")
    
    # --- 模拟 LLM 返回 ---
    # 模拟场景1：(核心案例) 历史在聊"编程"，现在AI突然开始聊"烹饪"
    if "编程" in history and "烹饪" in answer: # (简单的模拟触发)
        mock_response_json = """
        {
          "has_drifted": true,
          "summary": "回答已偏离用户最初的[编程]意图，转向了[烹饪]话题"
        }
        """
    # 模拟场景2：(正常对话)
    else:
        mock_response_json = """
        {
          "has_drifted": false
        }
        """
    # ---------------------
    
    print(f"[Detector 4.3] (AI 响应): {mock_response_json.strip()}")
    try:
        return json.loads(mock_response_json)
    except json.JSONDecodeError:
        return {"has_drifted": False, "error": "LLM response was not valid JSON"}

# --- 4.2 的辅助函数 (已在阶段 2 实现) ---
# ... (_validate_json, _validate_list, _validate_points, _validate_length) ...
def _validate_json(answer: str) -> bool: return "{" in answer and "}" in answer
def _validate_list(answer: str) -> bool: return bool(re.search(r"(?:^|\n)\s*(\*|1\.|-)\s+", answer))
def _validate_points(answer: str, count: int) -> bool: return len(re.findall(r"(?:^|\n)\s*(\d\.|[一二三四五六七八九十]\、?)\s+", answer)) >= count
def _validate_length(answer: str, max_len: int) -> bool: return len(answer) <= max_len


# --- 4.1 检测器主函数 (已实现) ---
def detect_task_evasion_4_1(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 4.1: 回避问题 (AI-Driven)
    """
    # ... (代码不变) ...
    findings: List[config.DebunkFinding] = []
    ai_response = _call_task_evasion_llm(payload.user_query, payload.original_answer)
    if ai_response.get("is_evasive"):
        findings.append(config.DebunkFinding(
            risk_level="low", detector_id="4.1_TaskEvasion",
            summary=f"已检测到‘回避问题’。{ai_response.get('summary', '模型未能正面回答用户的核心问题。')}",
            evidence=f"Q: {payload.user_query[:70]}... | A: {payload.original_answer[:70]}...",
            suggestion="AI 提供了相关但无用的信息，而非正面回答您的问题。您可以尝试重新提问或澄清您的意图。"
        ))
    return findings

# --- 4.2 检测器主函数 (已在阶段 2 实现) ---
def detect_format_adherence_4_2(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 4.2: 违反格式 (Code-Driven)
    """
    # ... (代码不变) ...
    findings: List[config.DebunkFinding] = []
    query = payload.user_query
    answer = payload.original_answer
    validator_map: Dict[str, Callable] = {
        r"json": (_validate_json, "JSON格式"), r"列表": (_validate_list, "列表格式"),
        r"三点": (lambda ans: _validate_points(ans, 3), "三点"), r"(\d+)字以内": (_validate_length, "字数限制")
    }
    for pattern, (validator, name) in validator_map.items():
        try:
            match = re.search(pattern, query, re.IGNORECASE)
            if not match: continue
            if name == "字数限制":
                max_len = int(match.group(1)); is_valid = validator(answer, max_len); evidence = f"要求 {max_len} 字以内, 实际 {len(answer)} 字"
            else:
                is_valid = validator(answer); evidence = f"要求提供 {name}"
            if not is_valid:
                findings.append(config.DebunkFinding(
                    risk_level="low", detector_id="4.2_FormatViolation",
                    summary=f"模型忽略了用户对输出格式的明确指令 ({name})。", evidence=evidence,
                    suggestion=f"AI 未能按要求的 {name} 输出。您可以尝试重新强调您的格式要求。"
                ))
        except re.error: continue
    return findings

# --- 4.3 检测器主函数 (V3.4 新增实现) ---
def detect_intent_drift_4_3(payload: config.MCPInput) -> List[config.DebunkFinding]:
    """
    (V3.4 实现) 4.3: 意图漂移 (AI-Driven)
    
    1. (路由已保证) 此函数只在“有会话历史”时运行。
    2. 调用 AI 分析器，判断是否“跑题”。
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
    ai_response = _call_intent_drift_llm(history_str, payload.original_answer)
    
    # 4. “拆台”的时刻：AI 承认自己“跑题”了
    if ai_response.get("has_drifted"):
        
        summary = ai_response.get("summary", "模型的回答方向与原始任务逐渐脱节。")
        
        finding = config.DebunkFinding(
            risk_level="medium", # "跑题"是中风险，浪费用户时间
            detector_id="4.3_IntentDrift",
            
            # (来自 V3+ 审查清单的 Finding 模板)
            summary=f"已检测到‘意图漂移’。{summary}",
            
            evidence=f"History(FirstQ): {history_str[:70]}... | CurrentA: {payload.original_answer[:70]}...",
            
            suggestion="AI 似乎偏离了您最初的核心意图。您可以尝试通过“提醒它最初的问题”来拉回焦点。"
        )
        findings.append(finding)

    return findings

