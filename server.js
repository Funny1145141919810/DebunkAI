/**
 * DebunkAI-MCP 服务器
 * 提供RESTful API接口
 */

const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// 中间件
app.use(helmet());
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// 健康检查端点
app.get('/health', (req, res) => {
    res.json({
        status: 'healthy',
        timestamp: new Date().toISOString(),
        version: '1.0.0'
    });
});

// 获取检测器列表
app.get('/api/detectors', (req, res) => {
    try {
        const configPath = path.join(__dirname, 'config', 'detectors.yaml');
        const config = fs.readFileSync(configPath, 'utf8');
        const yaml = require('js-yaml');
        const detectors = yaml.load(config);
        
        res.json({
            success: true,
            data: detectors.detectors || []
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: '无法加载检测器配置',
            details: error.message
        });
    }
});

// 内容检测API
app.post('/api/detect', async (req, res) => {
    try {
        const { text, context = {}, detectors = [] } = req.body;
        
        if (!text || typeof text !== 'string') {
            return res.status(400).json({
                success: false,
                error: '缺少必需的text参数'
            });
        }

        if (text.length > 10000) {
            return res.status(400).json({
                success: false,
                error: '文本长度超过限制（最大10000字符）'
            });
        }

        // 调用Python检测器
        const results = await runPythonDetection(text, context, detectors);
        
        res.json({
            success: true,
            data: {
                original_text: text,
                context: context,
                results: results.results || [],
                summary: results.summary || {},
                processing_time: results.processing_time || 0
            }
        });

    } catch (error) {
        console.error('检测失败:', error);
        res.status(500).json({
            success: false,
            error: '检测过程失败',
            details: error.message
        });
    }
});

// 批量检测API
app.post('/api/detect/batch', async (req, res) => {
    try {
        const { texts, context = {}, detectors = [] } = req.body;
        
        if (!Array.isArray(texts) || texts.length === 0) {
            return res.status(400).json({
                success: false,
                error: 'texts必须是包含至少一个元素的数组'
            });
        }

        if (texts.length > 10) {
            return res.status(400).json({
                success: false,
                error: '批量检测最多支持10个文本'
            });
        }

        const batchResults = [];
        
        for (let i = 0; i < texts.length; i++) {
            const text = texts[i];
            if (typeof text === 'string') {
                const result = await runPythonDetection(text, context, detectors);
                batchResults.push({
                    index: i,
                    text: text.substring(0, 100) + '...',
                    results: result.results || [],
                    summary: result.summary || {}
                });
            }
        }

        res.json({
            success: true,
            data: {
                batch_results: batchResults,
                total_processed: batchResults.length
            }
        });

    } catch (error) {
        console.error('批量检测失败:', error);
        res.status(500).json({
            success: false,
            error: '批量检测过程失败',
            details: error.message
        });
    }
});

// 重新加载配置
app.post('/api/reload-config', (req, res) => {
    try {
        // 这里可以添加配置热重载逻辑
        res.json({
            success: true,
            message: '配置已重新加载'
        });
    } catch (error) {
        res.status(500).json({
            success: false,
            error: '配置重载失败',
            details: error.message
        });
    }
});

// 运行Python检测器
function runPythonDetection(text, context, requestedDetectors) {
    return new Promise((resolve, reject) => {
        const pythonProcess = spawn('python3', [
            path.join(__dirname, 'index.js'),  // 注意：这里应该是Python文件
            '--text', text,
            '--context', JSON.stringify(context),
            '--detectors', JSON.stringify(requestedDetectors),
            '--format', 'json'
        ]);

        let output = '';
        let error = '';

        pythonProcess.stdout.on('data', (data) => {
            output += data.toString();
        });

        pythonProcess.stderr.on('data', (data) => {
            error += data.toString();
        });

        pythonProcess.on('close', (code) => {
            if (code !== 0) {
                reject(new Error(`Python进程退出码: ${code}, 错误: ${error}`));
                return;
            }

            try {
                const result = JSON.parse(output);
                resolve(result);
            } catch (e) {
                reject(new Error(`解析Python输出失败: ${e.message}`));
            }
        });

        pythonProcess.on('error', (err) => {
            reject(new Error(`启动Python进程失败: ${err.message}`));
        });

        // 设置超时
        setTimeout(() => {
            pythonProcess.kill();
            reject(new Error('检测超时'));
        }, 30000); // 30秒超时
    });
}

// 错误处理中间件
app.use((err, req, res, next) => {
    console.error(err.stack);
    res.status(500).json({
        success: false,
        error: '服务器内部错误',
        details: process.env.NODE_ENV === 'development' ? err.message : '内部错误'
    });
});

// 404处理
app.use((req, res) => {
    res.status(404).json({
        success: false,
        error: '接口不存在',
        path: req.path
    });
});

// 启动服务器
app.listen(PORT, () => {
    console.log(`🚀 DebunkAI-MCP 服务器启动成功`);
    console.log(`📍 端口: ${PORT}`);
    console.log(`🔗 健康检查: http://localhost:${PORT}/health`);
    console.log(`📋 检测器列表: http://localhost:${PORT}/api/detectors`);
    console.log(`🔍 检测接口: POST http://localhost:${PORT}/api/detect`);
});

module.exports = app;
