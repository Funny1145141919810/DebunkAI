import json
from typing import List, Dict, Any
import config  # 导入我们的配置和 Pydantic 模型

def _calculate_overall_risk(findings: List[config.DebunkFinding]) -> str:
    """更精确的风险计算"""
    if not findings:
        return "low"
    
    risk_weights = {"high": 3, "medium": 2, "low": 1, "info": 0}
    max_risk = max(findings, key=lambda x: risk_weights[x.risk_level])
    return max_risk.risk_level if max_risk.risk_level != "info" else "low"

def _call_llm_narrator(findings_json: str) -> str:
    """
    (模拟) 调用 LLM (通义千问) 来执行“叙述”任务。
    
    在真实场景中：
    1. 你会使用通义千问的 SDK。
    2. System Prompt = config.HUMOR_CONFIG.PERSONA_PROMPT
    3. User Prompt = f"分析报告 (JSON): \n {findings_json}"
    4. 期望 LLM 返回一个 JSON 字符串。
    """
    print(f"\n[Narrator Engine] 正在调用 LLM...")
    print(f"[Narrator Engine] (System Prompt: 使用 'HUMOR_CONFIG.PERSONA_PROMPT')")
    print(f"[Narrator Engine] (User Prompt: 传入 {len(findings_json)} 字节的 findings...)")
    
    # --- 模拟 LLM 返回 ---
    # 我们直接使用 config 中定义的“案例2”作为模拟返回
    # 
    # 假设传入的 findings 是:
    # [{"risk_level": "medium", "detector_id": "1.1_GroundingFailure", ...}]
    #
    # LLM 会根据我们的 PERSONA_PROMPT 返回如下 JSON：
    mock_response_json = """
    {
      "executive_summary": "已检测到‘事实未落地’(Ungrounded)。模型在面对一个具体科学断言时，选择了‘凭记忆作答’，而非调用工具核查。",
      "commentary": "模型对‘苹果能提高智商’这一论断非常自信，自信到它认为完全没有必要去查证一下。"
    }
    """
    # ---------------------
    
    print("[Narrator Engine] LLM 已返回“客观总结”与“冷面吐槽”。")
    return mock_response_json
    

def generate_final_response(
    findings: List[config.DebunkFinding], 
    payload: config.MCPInput
) -> config.DebunkAIResponse:
    """
    (V3.4) 叙述引擎的主函数。
    
    1. 计算总体风险。
    2. (如果没发现问题，返回一个“安全”响应)。
    3. 将 Findings 序列化，调用 LLM 进行“解释+吐槽”。
    4. 组装并返回最终的 DebunkAIResponse 对象。
    """
    
    # 1. 计算总体风险
    overall_risk = _calculate_overall_risk(findings)
    
    # 2. 如果没有发现任何问题 (findings 列表为空)
    if not findings:
        return config.DebunkAIResponse(
            executive_summary="未检测到明显问题。模型的回答在事实性、逻辑性和任务遵循性上均通过了审查。",
            commentary="此次表现符合预期。没有发现值得‘拆台’的漏洞。",
            overall_risk="low",
            findings=[]
        )
        
    # 3. 将 Findings 序列化为 JSON，准备喂给 LLM
    # (我们使用 Pydantic 的 .model_dump() 来确保 JSON 干净)
    findings_data = [f.model_dump() for f in findings]
    findings_json = json.dumps(findings_data, indent=2, ensure_ascii=False)
    
    # 4. 调用 LLM (叙述官)
    try:
        llm_response_str = _call_llm_narrator(findings_json)
        llm_response_data = json.loads(llm_response_str)
        
        summary = llm_response_data.get("executive_summary", "总结生成失败。")
        commentary = llm_response_data.get("commentary", "吐槽生成失败。")
        
    except Exception as e:
        print(f"[Narrator Engine] 严重错误: LLM 响应解析失败! {e}")
        summary = "DebunkAI 叙述引擎在解析 AI 响应时出错。"
        commentary = "我的吐槽 AI 好像也需要被吐槽一下。"
        overall_risk = "high" # 将风险提级，因为审查本身失败了
        
    # 5. 组装并返回最终的 DebunkAIResponse 对象
    return config.DebunkAIResponse(
        executive_summary=summary,
        commentary=commentary,
        overall_risk=overall_risk,
        findings=findings # 附上原始的、详细的 findings 列表
    )
