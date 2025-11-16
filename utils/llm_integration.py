import os
import json
import httpx
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

class TongyiLLM:
    """通义千问大模型集成类"""
    
    def __init__(self):
        self.api_key = os.getenv("TONGYI_API_KEY")
        self.base_url = os.getenv("TONGYI_BASE_URL", "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation")
        
    async def call_llm(self, prompt: str, system_prompt: str = None, temperature: float = 0.1) -> Dict[str, Any]:
        """
        调用通义千问大模型
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": "qwen-max",
            "input": {"messages": messages},
            "parameters": {
                "temperature": temperature,
                "result_format": "message"
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.base_url, json=payload, headers=headers)
                response.raise_for_status()
                
                result = response.json()
                return {
                    "success": True,
                    "content": result.get("output", {}).get("choices", [{}])[0].get("message", {}).get("content", ""),
                    "raw_response": result
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "content": ""
            }

class BatchLLMProcessor:
    """批量LLM处理器"""
    
    def __init__(self, batch_size: int = 10, max_wait_time: float = 0.5):
        self.batch_size = batch_size
        self.max_wait_time = max_wait_time
        self._batch_queue: List[Dict] = []
        self._processing = False
    
    async def add_request(self, prompt: str, system_prompt: str = None) -> str:
        """添加请求到批处理队列"""
        request_id = hashlib.md5(f"{prompt}_{system_prompt}".encode()).hexdigest()
        
        self._batch_queue.append({
            "request_id": request_id,
            "prompt": prompt,
            "system_prompt": system_prompt
        })
        
        # 如果达到批处理大小或超时，立即处理
        if len(self._batch_queue) >= self.batch_size:
            return await self._process_batch()
        
        # 否则等待更多请求
        await asyncio.sleep(self.max_wait_time)
        if len(self._batch_queue) > 0:
            return await self._process_batch()
        
        return request_id
    
    async def _process_batch(self) -> Dict[str, Any]:
        """处理批处理请求"""
        if self._processing or not self._batch_queue:
            return {}
        
        self._processing = True
        try:
            batch_requests = self._batch_queue.copy()
            self._batch_queue.clear()
            
            # 合并所有提示词
            combined_prompt = self._combine_prompts(batch_requests)
            
            # 调用LLM
            result = await tongyi_llm.call_llm(combined_prompt)
            
            # 解析并分发结果
            return self._distribute_results(batch_requests, result)
        finally:
            self._processing = False
    
    def _combine_prompts(self, requests: List[Dict]) -> str:
        """合并多个提示词"""
        combined = "请批量处理以下多个分析请求：\n\n"
        for i, req in enumerate(requests, 1):
            combined += f"请求 {i} (ID: {req['request_id']}):\n"
            combined += f"提示词: {req['prompt']}\n"
            if req['system_prompt']:
                combined += f"系统提示: {req['system_prompt']}\n"
            combined += "\n" + "="*50 + "\n"
        
        combined += "\n请为每个请求提供独立的JSON响应。"
        return combined

# 全局LLM实例
tongyi_llm = TongyiLLM()