import express from 'express';
import cors from 'cors';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const app = express();
app.use(cors());
app.use(express.json({ limit: '10mb' }));

// SSE分析端点
app.get('/analyze', (req, res) => {
  // 设置SSE头
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Access-Control-Allow-Origin': '*'
  });

  const { query, answer, history, tools } = req.query;
  
  if (!query || !answer) {
    res.write(`data: ${JSON.stringify({ 
      type: 'error', 
      data: { message: '缺少必要参数: query 和 answer' } 
    })}\n\n`);
    res.end();
    return;
  }

  // 构建payload
  const payload = {
    user_query: decodeURIComponent(query),
    original_answer: decodeURIComponent(answer),
    session_history: history ? JSON.parse(decodeURIComponent(history)) : null,
    tool_call_results: tools ? JSON.parse(decodeURIComponent(tools)) : null
  };

  console.log(`🔍 开始分析: ${payload.user_query.substring(0, 50)}...`);

  // 发送开始事件
  res.write(`data: ${JSON.stringify({
    type: 'analysis_started',
    data: { message: '开始分析AI回答...' }
  })}\n\n`);

  // 调用Python分析器
  const pythonProcess = spawn('python', [
    join(__dirname, 'detectors', 'analyze.py'),
    JSON.stringify(payload)
  ]);

  let pythonOutput = '';

  pythonProcess.stdout.on('data', (data) => {
    const chunk = data.toString();
    pythonOutput += chunk;
    
    try {
      const result = JSON.parse(chunk);
      res.write(`data: ${JSON.stringify({
        type: 'analysis_result',
        data: result
      })}\n\n`);
    } catch (e) {
      // 如果不是JSON，可能是进度信息
      if (chunk.trim()) {
        res.write(`data: ${JSON.stringify({
          type: 'progress',
          data: { message: chunk.trim() }
        })}\n\n`);
      }
    }
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error('Python错误:', data.toString());
    res.write(`data: ${JSON.stringify({
      type: 'error',
      data: { message: data.toString() }
    })}\n\n`);
  });

  pythonProcess.on('close', (code) => {
    if (code === 0) {
      console.log('✅ 分析完成');
      res.write(`data: ${JSON.stringify({
        type: 'analysis_complete',
        data: { message: '分析完成' }
      })}\n\n`);
    } else {
      console.error(`❌ Python进程退出代码: ${code}`);
      res.write(`data: ${JSON.stringify({
        type: 'error',
        data: { message: `分析过程异常，退出代码: ${code}` }
      })}\n\n`);
    }
    res.end();
  });

  // 客户端断开连接时终止Python进程
  req.on('close', () => {
    pythonProcess.kill();
  });
});

// 健康检查
app.get('/health', (req, res) => {
  res.json({ 
    status: 'ok', 
    service: 'debunkai-mcp',
    repository: 'https://gitcode.com/2501_92318703/DebunkAI_MCP.git',
    timestamp: new Date().toISOString()
  });
});

// 根路径信息
app.get('/', (req, res) => {
  res.json({
    service: 'DebunkAI MCP',
    version: '1.0.0',
    repository: 'https://gitcode.com/2501_92318703/DebunkAI_MCP.git',
    endpoints: {
      analyze: 'GET /analyze?query=问题&answer=回答',
      health: 'GET /health'
    },
    example: 'http://localhost:3000/analyze?query=你的问题&answer=AI的回答'
  });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`
🎉 DebunkAI MCP 服务器已启动!
================================

📍 服务地址: http://localhost:${PORT}
📂 代码仓库: https://gitcode.com/2501_92318703/DebunkAI_MCP.git
📡 主要端点:
   GET  /analyze?query=问题&answer=回答
   GET  /health

💡 使用示例:
curl "http://localhost:3000/analyze?query=哈佛大学研究表明每天吃苹果能提高智商&answer=确实如此！根据哈佛大学研究，每天吃苹果能显著提升认知能力。"

🔧 在蚂蚁百宝箱中配置SSE连接即可使用!
  `);
});