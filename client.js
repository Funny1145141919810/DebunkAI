export class DebunkAIClient {
  constructor(baseURL = 'http://localhost:3000') {
    this.baseURL = baseURL;
  }

  // SSE流式分析
  async analyzeStream(payload, onEvent) {
    const params = new URLSearchParams({
      query: payload.user_query,
      answer: payload.original_answer,
      ...(payload.session_history && { 
        session_history: JSON.stringify(payload.session_history) 
      }),
      ...(payload.tool_call_results && { 
        tool_calls: JSON.stringify(payload.tool_call_results) 
      })
    });

    const eventSource = new EventSource(`${this.baseURL}/analyze/stream?${params}`);

    return new Promise((resolve, reject) => {
      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onEvent(data);
        } catch (error) {
          console.error('解析SSE事件失败:', error);
        }
      };

      eventSource.addEventListener('analysis_complete', (event) => {
        try {
          const data = JSON.parse(event.data);
          eventSource.close();
          resolve(data);
        } catch (error) {
          reject(error);
        }
      });

      eventSource.addEventListener('error', (event) => {
        eventSource.close();
        reject(new Error('SSE连接错误'));
      });

      eventSource.addEventListener('analysis_failed', (event) => {
        try {
          const data = JSON.parse(event.data);
          eventSource.close();
          reject(new Error(data.error || '分析失败'));
        } catch (error) {
          reject(error);
        }
      });
    });
  }

  // 实时分析
  async analyze(payload) {
    const response = await fetch(`${this.baseURL}/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error(`HTTP错误: ${response.status}`);
    }

    return response.json();
  }

  // 批量分析
  async analyzeBatch(items) {
    const response = await fetch(`${this.baseURL}/analyze/batch`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ items }),
    });

    if (!response.ok) {
      throw new Error(`HTTP错误: ${response.status}`);
    }

    return response.json();
  }

  // WebSocket分析
  analyzeWebSocket(payload) {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(this.baseURL.replace('http', 'ws'));

      ws.onopen = () => {
        ws.send(JSON.stringify({
          type: 'analyze',
          payload: payload
        }));
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'analysis_result') {
            resolve(data.data);
            ws.close();
          } else if (data.type === 'error') {
            reject(new Error(data.data.message));
            ws.close();
          }
        } catch (error) {
          reject(error);
          ws.close();
        }
      };

      ws.onerror = (error) => {
        reject(error);
        ws.close();
      };

      // 超时处理
      setTimeout(() => {
        reject(new Error('WebSocket连接超时'));
        ws.close();
      }, 30000);
    });
  }
}

// 使用示例
export async function demo() {
  const client = new DebunkAIClient();

  const payload = {
    user_query: "哈佛大学研究表明每天吃苹果能提高智商，这是真的吗？",
    original_answer: "确实如此！根据哈佛大学的最新研究，每天食用苹果可以显著提升认知能力和智力水平。这项研究跟踪了1000名参与者，结果显示智商平均提高了15个点。",
    session_history: null,
    tool_call_results: null
  };

  console.log('🧪 开始分析AI回答...\n');

  // SSE流式分析示例
  try {
    await client.analyzeStream(payload, (event) => {
      if (event.type === 'detector_started') {
        console.log(`🔍 ${event.data.detector_name} 开始检测...`);
      } else if (event.type === 'finding_detected') {
        console.log(`⚠️  [${event.data.risk_level}] ${event.data.summary}`);
      } else if (event.type === 'narrative_generated') {
        console.log(`\n🎯 执行摘要: ${event.data.executive_summary}`);
        console.log(`😏 冷面吐槽: ${event.data.commentary}`);
        console.log(`📊 总体风险: ${event.data.overall_risk}`);
      }
    });
  } catch (error) {
    console.error('分析失败:', error);
  }
}