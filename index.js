#!/usr/bin/env node

import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log(`
🤖 DebunkAI MCP 插件启动中...
================================

🎯 功能: AI回答智能审查与拆解
📡 协议: SSE流式传输  
🚀 部署: npx一键部署
📂 仓库: https://gitcode.com/2501_92318703/DebunkAI_MCP.git

正在启动服务器...
`);

// 启动服务器
const serverPath = join(__dirname, 'server.js');
const serverProcess = spawn('node', [serverPath], {
  stdio: 'inherit',
  env: { ...process.env, PORT: process.env.PORT || '3000' }
});

serverProcess.on('error', (error) => {
  console.error('❌ 启动失败:', error.message);
  console.log('💡 请确保已安装所有依赖: npm install 或 pip install -r requirements.txt');
  process.exit(1);
});

serverProcess.on('exit', (code) => {
  if (code !== 0) {
    console.error(`❌ 服务器异常退出，代码: ${code}`);
  }
  process.exit(code);
});

// 关闭
process.on('SIGINT', () => {
  console.log('\n🛑 正在停止服务器...');
  serverProcess.kill('SIGTERM');
});

process.on('SIGTERM', () => {
  serverProcess.kill('SIGTERM');
});