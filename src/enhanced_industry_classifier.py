#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版行业分类器
通过多维度特征识别提高行业分类准确性
"""

import re
import json
from typing import Dict, List, Tuple, Optional

class EnhancedIndustryClassifier:
    """增强版行业分类器"""
    
    def __init__(self):
        # 详细的行业关键词映射
        self.industry_keywords = {
            "科技": {
                "keywords": ["科技", "技术", "软件", "信息", "数据", "网络", "互联", "智能", "电子", "通信", "计算机", "芯片", "半导体"],
                "company_suffixes": ["科技", "信息", "软件", "网络", "数据", "智能"],
                "stock_prefixes": ["300", "688"],  # 创业板、科创板
                "characteristics": {
                    "high_rd_ratio": True,
                    "high_growth": True,
                    "asset_light": True
                }
            },
            "金融": {
                "keywords": ["银行", "保险", "证券", "信托", "基金", "金融", "投资", "资本", "财富", "租赁"],
                "company_suffixes": ["银行", "保险", "证券", "信托", "基金", "金融", "投资"],
                "stock_prefixes": ["600", "000"],  # 主要在主板
                "characteristics": {
                    "high_leverage": True,
                    "regulated": True,
                    "stable_dividend": True
                }
            },
            "制造": {
                "keywords": ["制造", "机械", "设备", "工业", "重工", "装备", "精密", "自动化", "机器"],
                "company_suffixes": ["制造", "机械", "设备", "工业", "重工", "装备"],
                "stock_prefixes": ["600", "000", "002"],
                "characteristics": {
                    "high_assets": True,
                    "cyclical": True,
                    "capital_intensive": True
                }
            },
            "消费": {
                "keywords": ["食品", "饮料", "服装", "零售", "商贸", "消费", "品牌", "连锁", "超市", "百货"],
                "company_suffixes": ["食品", "饮料", "服装", "零售", "商贸", "消费"],
                "stock_prefixes": ["600", "000", "002"],
                "characteristics": {
                    "brand_value": True,
                    "stable_cash_flow": True,
                    "consumer_facing": True
                }
            },
            "医药": {
                "keywords": ["医药", "生物", "制药", "医疗", "健康", "药业", "生命", "诊断", "器械"],
                "company_suffixes": ["医药", "生物", "制药", "医疗", "健康", "药业"],
                "stock_prefixes": ["300", "688", "002"],
                "characteristics": {
                    "high_rd_ratio": True,
                    "regulated": True,
                    "long_cycle": True
                }
            },
            "能源": {
                "keywords": ["石油", "化工", "能源", "电力", "煤炭", "天然气", "新能源", "光伏", "风电"],
                "company_suffixes": ["石油", "化工", "能源", "电力", "煤炭"],
                "stock_prefixes": ["600", "000"],
                "characteristics": {
                    "commodity_driven": True,
                    "capital_intensive": True,
                    "cyclical": True
                }
            },
            "房地产": {
                "keywords": ["地产", "房地产", "置业", "开发", "建设", "物业", "城建"],
                "company_suffixes": ["地产", "置业", "开发", "建设", "物业"],
                "stock_prefixes": ["600", "000", "002"],
                "characteristics": {
                    "high_leverage": True,
                    "policy_sensitive": True,
                    "cyclical": True
                }
            },
            "交通运输": {
                "keywords": ["航空", "铁路", "港口", "物流", "运输", "快递", "货运", "客运"],
                "company_suffixes": ["航空", "铁路", "港口", "物流", "运输", "快递"],
                "stock_prefixes": ["600", "000", "002"],
                "characteristics": {
                    "asset_heavy": True,
                    "regulated": True,
                    "network_effect": True
                }
            }
        }
        
        # 已知公司行业映射（高准确性样本）
        self.known_companies = {
            "600519": {"name": "贵州茅台", "industry": "消费", "confidence": 0.95},
            "000858": {"name": "五粮液", "industry": "消费", "confidence": 0.95},
            "002415": {"name": "海康威视", "industry": "科技", "confidence": 0.95},
            "000725": {"name": "京东方", "industry": "科技", "confidence": 0.90},
            "600887": {"name": "伊利股份", "industry": "消费", "confidence": 0.95},
            "002304": {"name": "洋河股份", "industry": "消费", "confidence": 0.95},
            "600036": {"name": "招商银行", "industry": "金融", "confidence": 0.95},
            "000002": {"name": "万科A", "industry": "房地产", "confidence": 0.95},
            "600276": {"name": "恒瑞医药", "industry": "医药", "confidence": 0.95},
            "002142": {"name": "宁波银行", "industry": "金融", "confidence": 0.95}
        }
    
    def classify_industry(self, stock_code: str, company_name: str) -> Dict:
        """
        多维度行业分类
        
        Args:
            stock_code: 股票代码
            company_name: 公司名称
            
        Returns:
            分类结果字典
        """
        # 1. 优先使用已知公司映射
        if stock_code in self.known_companies:
            known_info = self.known_companies[stock_code]
            return {
                "industry": known_info["industry"],
                "confidence": known_info["confidence"],
                "method": "known_mapping",
                "details": f"已知公司: {known_info['name']}"
            }
        
        # 2. 多维度评分
        industry_scores = {}
        
        for industry, features in self.industry_keywords.items():
            score = 0
            details = []
            
            # 公司名称关键词匹配
            name_score = self._calculate_name_score(company_name, features["keywords"])
            score += name_score * 0.4
            if name_score > 0:
                details.append(f"名称匹配: {name_score:.2f}")
            
            # 公司后缀匹配
            suffix_score = self._calculate_suffix_score(company_name, features["company_suffixes"])
            score += suffix_score * 0.3
            if suffix_score > 0:
                details.append(f"后缀匹配: {suffix_score:.2f}")
            
            # 股票代码前缀匹配
            prefix_score = self._calculate_prefix_score(stock_code, features["stock_prefixes"])
            score += prefix_score * 0.2
            if prefix_score > 0:
                details.append(f"代码匹配: {prefix_score:.2f}")
            
            # 行业特征加权
            char_score = self._calculate_characteristic_score(stock_code, features["characteristics"])
            score += char_score * 0.1
            if char_score > 0:
                details.append(f"特征匹配: {char_score:.2f}")
            
            if score > 0:
                industry_scores[industry] = {
                    "score": score,
                    "details": details
                }
        
        # 3. 选择最高分行业
        if industry_scores:
            best_industry = max(industry_scores.keys(), key=lambda x: industry_scores[x]["score"])
            best_score = industry_scores[best_industry]["score"]
            
            # 设置置信度阈值
            if best_score >= 0.7:
                confidence = min(0.9, best_score)
            elif best_score >= 0.4:
                confidence = min(0.75, best_score)
            else:
                confidence = min(0.6, best_score)
            
            return {
                "industry": best_industry,
                "confidence": confidence,
                "method": "multi_dimension_scoring",
                "details": f"得分: {best_score:.2f}, 匹配: {', '.join(industry_scores[best_industry]['details'])}"
            }
        
        # 4. 默认分类
        return {
            "industry": "其他",
            "confidence": 0.3,
            "method": "default",
            "details": "无明确行业特征"
        }
    
    def _calculate_name_score(self, company_name: str, keywords: List[str]) -> float:
        """计算公司名称关键词匹配得分"""
        if not company_name:
            return 0
        
        matches = 0
        for keyword in keywords:
            if keyword in company_name:
                matches += 1
        
        return min(1.0, matches / len(keywords) * 3)  # 放大匹配效果
    
    def _calculate_suffix_score(self, company_name: str, suffixes: List[str]) -> float:
        """计算公司后缀匹配得分"""
        if not company_name:
            return 0
        
        for suffix in suffixes:
            if company_name.endswith(suffix):
                return 1.0
        
        return 0
    
    def _calculate_prefix_score(self, stock_code: str, prefixes: List[str]) -> float:
        """计算股票代码前缀匹配得分"""
        if not stock_code or len(stock_code) < 3:
            return 0
        
        code_prefix = stock_code[:3]
        if code_prefix in prefixes:
            return 1.0
        
        return 0
    
    def _calculate_characteristic_score(self, stock_code: str, characteristics: Dict) -> float:
        """根据行业特征计算得分（简化版）"""
        # 这里可以根据实际财务数据进行更精确的特征匹配
        # 目前使用简化的代码规律
        
        score = 0
        
        # 科创板/创业板通常是高科技
        if stock_code.startswith(("300", "688")) and characteristics.get("high_rd_ratio"):
            score += 0.5
        
        # 主板银行股通常是金融
        if stock_code.startswith(("600", "000")) and characteristics.get("regulated"):
            score += 0.3
        
        return min(1.0, score)
    
    def get_industry_characteristics(self, industry: str) -> Dict:
        """获取行业特征"""
        return self.industry_keywords.get(industry, {}).get("characteristics", {})
    
    def batch_classify(self, stock_data: List[Dict]) -> List[Dict]:
        """批量分类"""
        results = []
        
        for stock in stock_data:
            stock_code = stock.get("stock_code", "")
            company_name = stock.get("company_name", "")
            
            classification = self.classify_industry(stock_code, company_name)
            
            result = stock.copy()
            result.update({
                "industry": classification["industry"],
                "industry_confidence": classification["confidence"],
                "classification_method": classification["method"],
                "classification_details": classification["details"]
            })
            
            results.append(result)
        
        return results

def test_industry_classifier():
    """测试行业分类器"""
    classifier = EnhancedIndustryClassifier()
    
    test_stocks = [
        {"stock_code": "600519", "company_name": "贵州茅台股份有限公司"},
        {"stock_code": "002415", "company_name": "杭州海康威视数字技术股份有限公司"},
        {"stock_code": "600036", "company_name": "招商银行股份有限公司"},
        {"stock_code": "000002", "company_name": "万科企业股份有限公司"},
        {"stock_code": "300750", "company_name": "宁德时代新能源科技股份有限公司"},
        {"stock_code": "688981", "company_name": "中芯国际集成电路制造有限公司"}
    ]
    
    print("=== 增强版行业分类测试 ===")
    results = classifier.batch_classify(test_stocks)
    
    for result in results:
        print(f"\n股票: {result['stock_code']} - {result['company_name']}")
        print(f"行业: {result['industry']}")
        print(f"置信度: {result['industry_confidence']:.2f}")
        print(f"方法: {result['classification_method']}")
        print(f"详情: {result['classification_details']}")

if __name__ == "__main__":
    test_industry_classifier()