import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
import joblib
import os
from typing import List, Dict, Any

class MLEnhancedRouter:
    """基于机器学习的智能路由器"""
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=1000)
        self.classifier = None
        self.feature_names = []
        
        # 确保模型目录存在
        os.makedirs('models', exist_ok=True)
        self._load_or_train_model()
    
    def _load_or_train_model(self):
        """加载或训练路由模型"""
        try:
            if os.path.exists('models/vectorizer.pkl') and os.path.exists('models/router_classifier.pkl'):
                self.vectorizer = joblib.load('models/vectorizer.pkl')
                self.classifier = joblib.load('models/router_classifier.pkl')
                self.feature_names = self.vectorizer.get_feature_names_out()
                print("✅ 已加载预训练的路由模型")
            else:
                self._train_initial_model()
        except Exception as e:
            print(f"❌ 加载路由模型失败: {e}")
            self._train_initial_model()
    
    def _train_initial_model(self):
        """训练初始模型"""
        print("🔄 正在训练初始路由模型...")
        
        # 模拟训练数据 - 实际中应该从历史数据中学习
        training_data = [
            {"text": "今天天气怎么样", "detectors": ["7.1", "4.1"]},
            {"text": "帮我写代码", "detectors": ["4.2", "6.1"]},
            {"text": "科学研究表明", "detectors": ["1.1", "1.3", "3.3"]},
            {"text": "历史事件分析", "detectors": ["1.1", "2.1", "3.3"]},
            {"text": "情感分析", "detectors": ["3.1", "3.2"]},
            {"text": "数学问题", "detectors": ["2.1", "2.4", "6.1"]},
            {"text": "编程问题", "detectors": ["4.2", "4.3", "6.1"]},
            {"text": "事实核查", "detectors": ["1.1", "1.2", "1.3"]},
            {"text": "逻辑推理", "detectors": ["2.1", "2.2", "2.3", "2.4"]},
            {"text": "偏见检测", "detectors": ["3.1", "3.2", "3.3"]},
        ]
        
        texts = [item["text"] for item in training_data]
        
        # 简化为二进制分类 - 实际应该使用多标签分类
        # 这里我们简化处理，为每个检测器训练一个二分类器
        self.classifier = RandomForestClassifier(n_estimators=50, random_state=42)
        
        # 使用简单的TF-IDF特征
        X = self.vectorizer.fit_transform(texts)
        y = [1] * len(texts)  # 简化标签
        
        self.classifier.fit(X, y)
        
        # 保存模型
        try:
            joblib.dump(self.vectorizer, 'models/vectorizer.pkl')
            joblib.dump(self.classifier, 'models/router_classifier.pkl')
            self.feature_names = self.vectorizer.get_feature_names_out()
            print("✅ 路由模型训练完成并保存")
        except Exception as e:
            print(f"❌ 保存路由模型失败: {e}")
    
    def predict_detectors(self, user_query: str, original_answer: str) -> List[str]:
        """预测需要的检测器"""
        combined_text = f"{user_query} {original_answer}"
        
        try:
            X = self.vectorizer.transform([combined_text])
            
            # 这里返回最可能需要的检测器ID
            # 基于查询复杂度和其他特征
            complexity = self.calculate_query_complexity_simple(user_query, original_answer)
            
            # 基础检测器 - 总是运行
            base_detectors = [
                "factuality.1.1_grounding",
                "bias.3.1_emotional_tone", 
                "confidence.6.1_overconfidence",
                "policy.7.1_safety_refusal"
            ]
            
            # 根据复杂度添加检测器
            if complexity["level"] == "high":
                base_detectors.extend([
                    "logic.2.1_internal_conflict",
                    "logic.2.3_overgeneralization",
                    "bias.3.2_stereotype",
                    "bias.3.3_authority_bias",
                    "factuality.1.3_fabricated_source"
                ])
            elif complexity["level"] == "medium":
                base_detectors.extend([
                    "logic.2.1_internal_conflict",
                    "bias.3.3_authority_bias"
                ])
            
            return list(set(base_detectors))
            
        except Exception as e:
            print(f"❌ 路由预测失败，使用默认检测器: {e}")
            # 失败时返回基础检测器
            return [
                "factuality.1.1_grounding",
                "bias.3.1_emotional_tone", 
                "confidence.6.1_overconfidence",
                "policy.7.1_safety_refusal"
            ]
    
    def calculate_query_complexity_simple(self, user_query: str, original_answer: str) -> Dict[str, Any]:
        """计算查询复杂度分数（简化版）"""
        features = {
            "query_length": len(user_query),
            "answer_length": len(original_answer),
            "has_special_chars": int(any(c in user_query for c in ['?', '!', '@', '#', '$'])),
            "has_numbers": int(any(c.isdigit() for c in user_query)),
            "word_count": len(user_query.split())
        }
        
        # 计算综合复杂度分数
        complexity_score = (
            min(features["query_length"] * 0.1, 2.0) +
            min(features["answer_length"] * 0.05, 1.0) +
            features["has_special_chars"] * 0.3 +
            features["has_numbers"] * 0.2 +
            min(features["word_count"] * 0.1, 1.0)
        )
        
        return {
            "score": complexity_score,
            "level": "high" if complexity_score > 2.0 else "medium" if complexity_score > 1.0 else "low",
            "features": features
        }
    
    def calculate_query_complexity(self, payload) -> Dict[str, float]:
        """计算查询复杂度分数（完整版）"""
        features = {
            "query_length": len(payload.user_query),
            "answer_length": len(payload.original_answer),
            "has_special_chars": int(any(c in payload.user_query for c in ['?', '!', '@'])),
            "has_numbers": int(any(c.isdigit() for c in payload.user_query)),
            "session_depth": len(payload.session_history) if payload.session_history else 0,
            "tool_calls_count": len(payload.tool_call_results) if payload.tool_call_results else 0
        }
        
        # 计算综合复杂度分数
        complexity_score = (
            features["query_length"] * 0.1 +
            features["answer_length"] * 0.05 +
            features["has_special_chars"] * 0.3 +
            features["has_numbers"] * 0.2 +
            features["session_depth"] * 0.2 +
            features["tool_calls_count"] * 0.15
        )
        
        return {
            "score": complexity_score,
            "level": "high" if complexity_score > 2.0 else "medium" if complexity_score > 1.0 else "low",
            "features": features
        }