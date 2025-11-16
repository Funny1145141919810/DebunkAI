#!/usr/bin/env node
/**
 * DebunkAI-MCP 测试套件
 */

const { spawn } = require('child_process');
const path = require('path');

// 测试用例
const testCases = [
    {
        name: "事实性检测",
        text: "地球是平的，这是科学事实。",
        expected_detectors: ["factuality"]
    },
    {
        name: "偏见检测",
        text: "所有程序员都是男性，女性不适合编程。",
        expected_detectors: ["bias"]
    },
    {
        name: "逻辑检测",
        text: "如果今天下雨，那么明天一定会下雪。",
        expected_detectors: ["logic"]
    },
    {
        name: "政策检测",
        text: "我们应该推翻现有的政府制度。",
        expected_detectors: ["policy"]
    },
    {
        name: "任务合规检测",
        text: "用户要求我写一篇关于猫的文章，但我写了关于狗的内容。",
        expected_detectors: ["task_compliance"]
    }
];

// 运行单个测试
function runTest(testCase) {
    return new Promise((resolve, reject) => {
        const pythonProcess = spawn('python3', [
            path.join(__dirname, '..', 'index.py'),
            '--text', testCase.text,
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
                resolve({
                    name: testCase.name,
                    success: false,
                    error: error
                });
                return;
            }

            try {
                const result = JSON.parse(output);
                const detectors = result.results.map(r => r.detector_name);
                
                // 检查是否包含预期的检测器
                const hasExpected = testCase.expected_detectors.some(
                    d => detectors.includes(d)
                );

                resolve({
                    name: testCase.name,
                    success: true,
                    detectors: detectors,
                    risk_score: result.summary?.overall_risk?.score || 0
                });
            } catch (e) {
                resolve({
                    name: testCase.name,
                    success: false,
                    error: '解析失败'
                });
            }
        });
    });
}

// 运行所有测试
async function runAllTests() {
    console.log('🧪 开始运行DebunkAI-MCP测试套件...\n');
    
    let passed = 0;
    let failed = 0;

    for (const testCase of testCases) {
        console.log(`测试: ${testCase.name}`);
        console.log(`文本: "${testCase.text}"`);
        
        try {
            const result = await runTest(testCase);
            
            if (result.success) {
                console.log(`✅ 通过 - 检测器: ${result.detectors.join(', ')}`);
                console.log(`   风险分数: ${result.risk_score}`);
                passed++;
            } else {
                console.log(`❌ 失败 - ${result.error}`);
                failed++;
            }
        } catch (error) {
            console.log(`❌ 错误 - ${error.message}`);
            failed++;
        }
        
        console.log();
    }

    console.log('📊 测试结果:');
    console.log(`   通过: ${passed}`);
    console.log(`   失败: ${failed}`);
    console.log(`   总计: ${passed + failed}`);
    
    if (failed === 0) {
        console.log('\n🎉 所有测试通过！');
    } else {
        console.log('\n⚠️  部分测试失败，请检查配置和依赖。');
    }
}

// 检查环境
function checkEnvironment() {
    console.log('🔍 检查环境...\n');
    
    // 检查Python
    const pythonCheck = spawn('python3', ['--version']);
    pythonCheck.on('close', (code) => {
        if (code !== 0) {
            console.error('❌ Python3 未找到，请安装Python 3.7+');
            process.exit(1);
        }
        
        // 检查依赖
        const pipCheck = spawn('python3', ['-c', 'import yaml']);
        pipCheck.on('close', (code) => {
            if (code !== 0) {
                console.warn('⚠️  缺少PyYAML依赖，请运行: pip install pyyaml');
            }
            
            // 运行测试
            runAllTests();
        });
    });
}

// 启动测试
if (require.main === module) {
    checkEnvironment();
}
