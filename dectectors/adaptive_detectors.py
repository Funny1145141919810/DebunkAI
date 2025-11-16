import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Any

class AdaptiveDetector:
    """自适应检测器基类"""
    
    def __init__(self, detector_id: str):
        self.detector_id = detector_id
        self.performance_db = "data/detector_performance.db"
        self._init_database()
    
    def _init_database(self):
        """初始化性能数据库"""
        with sqlite3.connect(self.performance_db) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS detector_performance (
                    detector_id TEXT,
                    timestamp DATETIME,
                    execution_time REAL,
                    findings_count INTEGER,
                    confidence_avg REAL,
                    user_feedback INTEGER,
                    PRIMARY KEY (detector_id, timestamp)
                )
            ''')
    
    async def record_performance(self, execution_time: float, findings_count: int, confidence_avg: float):
        """记录检测器性能"""
        with sqlite3.connect(self.performance_db) as conn:
            conn.execute('''
                INSERT INTO detector_performance 
                (detector_id, timestamp, execution_time, findings_count, confidence_avg)
                VALUES (?, ?, ?, ?, ?)
            ''', (self.detector_id, datetime.now(), execution_time, findings_count, confidence_avg))
    
    def get_performance_stats(self, days: int = 7) -> Dict[str, Any]:
        """获取性能统计"""
        with sqlite3.connect(self.performance_db) as conn:
            cursor = conn.execute('''
                SELECT 
                    AVG(execution_time) as avg_time,
                    AVG(findings_count) as avg_findings,
                    AVG(confidence_avg) as avg_confidence,
                    COUNT(*) as total_runs
                FROM detector_performance 
                WHERE detector_id = ? AND timestamp > ?
            ''', (self.detector_id, datetime.now() - timedelta(days=days)))
            
            result = cursor.fetchone()
            return {
                "avg_execution_time": result[0] or 0,
                "avg_findings_count": result[1] or 0,
                "avg_confidence": result[2] or 0,
                "total_runs": result[3] or 0
            }
    
    def should_activate(self, payload) -> bool:
        """基于历史性能决定是否激活"""
        stats = self.get_performance_stats()
        
        # 如果检测器很少发现问题，降低激活频率
        if stats["avg_findings_count"] < 0.1 and stats["total_runs"] > 50:
            return np.random.random() < 0.3  # 30%概率激活
        
        # 如果执行时间过长，在简单查询中跳过
        if stats["avg_execution_time"] > 2.0 and len(payload.user_query) < 20:
            return False
        
        return True