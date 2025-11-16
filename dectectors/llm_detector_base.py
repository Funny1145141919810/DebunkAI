import asyncio
import json
from typing import Dict, Any, List
from utils.llm_integration import tongyi_llm

class LLMDetectorBase:
    """LLM检测器基类"""
    
    def __init__(self):
        self.llm = tongyi_llm
        self.max_retries = 3
        
    async def call_llm_with_retry(self, prompt: str, system_prompt: str = None) -> Dict[str, Any]:
        """带重试机制的LLM调用"""
        for attempt in range(self.max_retries):
            try:
                result = await self.llm.call_llm(prompt, system_prompt)
                if result["success"]:
                    # 尝试解析JSON响应
                    content = result["content"].strip()
                    if content.startswith("```json"):
                        content = content[7:-3].strip()  # 去除代码块标记
                    
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError:
                        # 如果不是标准JSON，返回原始内容
                        return {"raw_response": content}
                else:
                    print(f"LLM调用失败 (尝试 {attempt + 1}): {result['error']}")
                    
            except Exception as e:
                print(f"LLM调用异常 (尝试 {attempt + 1}): {str(e)}")
                
            if attempt < self.max_retries - 1:
                await asyncio.sleep(1)  # 重试前等待
        
        return {"error": "LLM调用失败"}
    
    async def analyze_with_llm(self, prompt_template: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """使用LLM进行分析"""
        prompt = prompt_template.format(**context)
        return await self.call_llm_with_retry(prompt)