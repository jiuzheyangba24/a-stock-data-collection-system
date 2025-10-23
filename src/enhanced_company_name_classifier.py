#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强的公司名称SOE分类器
基于替代方法测试结果，实现更准确的国有企业分类
"""

import logging
import pandas as pd
import json
import re
from typing import Dict, List, Tuple

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancedCompanyNameClassifier:
    """增强的公司名称分类器"""
    
    def __init__(self):
        self.load_classification_rules()
    
    def load_classification_rules(self):
        """加载分类规则"""
        
        # 明确的国有企业关键词（高置信度）
        self.definite_soe_keywords = {
            # 四大行
            'major_banks': ['工商银行', '建设银行', '中国银行', '农业银行'],
            
            # 央企关键词（精确匹配）
            'central_enterprises': [
                '中国石油', '中国石化', '中海油', '中国神华', '国家电网', '南方电网',
                '中国移动', '中国联通', '中国电信', '中国建筑', '中国中铁', '中国铁建',
                '中国交建', '中国能建', '中国华能', '中国大唐', '中国华电', '国家电投',
                '中国三峡', '中国五矿', '中国有色', '中国黄金', '中国铝业', '宝钢集团',
                '中国一汽', '东风汽车', '中国兵器', '中国航天', '中国航空', '中国船舶',
                '中国电子', '中国通用', '中国机械', '中国化工', '中粮集团', '中储粮',
                '华润集团', '招商局集团'
            ],
            
            # 政策性银行
            'policy_banks': ['国家开发银行', '中国进出口银行', '农业发展银行'],
            
            # 地方国资明确标识
            'local_state_clear': [
                '国资委', '国资公司', '国有资产', '财政局', '市政府', '省政府',
                '投资集团', '控股集团', '发展集团', '建设集团'
            ]
        }
        
        # 可能的国有企业关键词（中等置信度）
        self.likely_soe_keywords = {
            # 地方国资相关
            'local_indicators': [
                '上海国际', '深圳投资', '北京控股', '广州发展', '天津发展',
                '重庆', '苏州', '杭州', '成都', '武汉', '西安', '沈阳'
            ],
            
            # 行业国企特征
            'industry_indicators': [
                '电力', '燃气', '水务', '港口', '机场', '高速', '地铁',
                '钢铁', '有色', '煤炭', '化工', '建材', '军工'
            ],
            
            # 国企常见词汇
            'common_soe_words': [
                '集团', '控股', '股份', '有限公司'
            ]
        }
        
        # 明确的民营企业关键词（排除规则）
        self.definite_private_keywords = [
            # 知名民营企业
            '平安', '腾讯', '阿里巴巴', '百度', '京东', '美团', '滴滴',
            '恒大', '万达', '碧桂园', '融创', '泛海', '复星', '海航',
            '吉利', '比亚迪', '小米', '华为', '联想', '新东方', '好未来',
            
            # 民营特征词
            '私人', '民营', '个人', '家族'
        ]
        
        # 特殊案例映射（基于实际控制关系）
        self.special_cases = {
            # 实际为国有但名称不明显的
            'hidden_soe': {
                '万科': '深圳地铁集团（国有）',
                '招商银行': '招商局集团（央企）',
                '浦发银行': '上海国资委',
                '兴业银行': '福建省财政厅',
                '华夏银行': '首钢集团（国有）'
            },
            
            # 实际为民营但可能误判的
            'hidden_private': {
                '平安银行': '平安集团（民营）',
                '民生银行': '民营股东控制',
                '光大银行': '中央汇金（国有）'  # 实际是国有
            }
        }
    
    def classify_by_exact_match(self, company_name: str) -> Tuple[int, str, float]:
        """精确匹配分类"""
        
        # 检查特殊案例
        for hidden_name, controller in self.special_cases['hidden_soe'].items():
            if hidden_name in company_name:
                return 1, f"特殊案例-国有: {controller}", 0.9
        
        for hidden_name, controller in self.special_cases['hidden_private'].items():
            if hidden_name in company_name:
                if '国有' in controller:
                    return 1, f"特殊案例-国有: {controller}", 0.9
                else:
                    return 0, f"特殊案例-民营: {controller}", 0.9
        
        # 检查明确的民营企业
        for keyword in self.definite_private_keywords:
            if keyword in company_name:
                return 0, f"明确民营关键词: {keyword}", 0.95
        
        # 检查明确的国有企业
        for category, keywords in self.definite_soe_keywords.items():
            for keyword in keywords:
                if keyword in company_name:
                    confidence = 0.95 if category in ['major_banks', 'policy_banks'] else 0.9
                    return 1, f"明确国有-{category}: {keyword}", confidence
        
        return -1, "无精确匹配", 0.0
    
    def classify_by_fuzzy_match(self, company_name: str) -> Tuple[int, str, float]:
        """模糊匹配分类"""
        
        score = 0.0
        evidence = []
        
        # 检查可能的国有企业关键词
        for category, keywords in self.likely_soe_keywords.items():
            for keyword in keywords:
                if keyword in company_name:
                    if category == 'local_indicators':
                        score += 0.3
                    elif category == 'industry_indicators':
                        score += 0.2
                    elif category == 'common_soe_words':
                        score += 0.1
                    evidence.append(f"{category}: {keyword}")
        
        # 基于"中国"开头的特殊处理
        if company_name.startswith('中国') and len(company_name) > 3:
            # 排除一些民营的"中国XX"
            private_china_companies = ['中国平安', '中国恒大', '中国民生']
            if not any(pc in company_name for pc in private_china_companies):
                score += 0.4
                evidence.append("中国开头的公司")
        
        # 基于"国家"、"中央"等词汇
        state_prefixes = ['国家', '中央', '全国']
        for prefix in state_prefixes:
            if company_name.startswith(prefix):
                score += 0.5
                evidence.append(f"国有前缀: {prefix}")
        
        confidence = min(score, 0.8)  # 模糊匹配最高置信度0.8
        
        if score >= 0.5:
            return 1, f"可能国有 ({'; '.join(evidence[:3])})", confidence
        elif score >= 0.2:
            return 1, f"倾向国有 ({'; '.join(evidence[:3])})", confidence * 0.7
        else:
            return 0, "倾向民营 (无明显国有特征)", 0.3
    
    def classify_company(self, company_name: str) -> Dict:
        """综合分类方法"""
        
        # 清理公司名称
        clean_name = company_name.replace('股份有限公司', '').replace('有限公司', '').replace('集团', '').strip()
        
        # 1. 精确匹配
        exact_result, exact_evidence, exact_confidence = self.classify_by_exact_match(clean_name)
        
        if exact_result != -1:
            return {
                'company_name': company_name,
                'clean_name': clean_name,
                'soe_classification': exact_result,
                'method': 'exact_match',
                'evidence': exact_evidence,
                'confidence': exact_confidence,
                'confidence_level': 'high' if exact_confidence >= 0.8 else 'medium'
            }
        
        # 2. 模糊匹配
        fuzzy_result, fuzzy_evidence, fuzzy_confidence = self.classify_by_fuzzy_match(clean_name)
        
        return {
            'company_name': company_name,
            'clean_name': clean_name,
            'soe_classification': fuzzy_result,
            'method': 'fuzzy_match',
            'evidence': fuzzy_evidence,
            'confidence': fuzzy_confidence,
            'confidence_level': 'high' if fuzzy_confidence >= 0.7 else 'medium' if fuzzy_confidence >= 0.4 else 'low'
        }
    
    def batch_classify(self, companies: List[str]) -> List[Dict]:
        """批量分类"""
        results = []
        
        for company in companies:
            result = self.classify_company(company)
            results.append(result)
            logger.info(f"📊 {company}: {result['soe_classification']} ({result['confidence']:.2f}) - {result['evidence']}")
        
        return results

def test_enhanced_classifier():
    """测试增强分类器"""
    logger.info("🚀 测试增强的公司名称分类器")
    logger.info("=" * 80)
    
    # 测试公司列表
    test_companies = [
        # 明确的国有企业
        '中国工商银行股份有限公司',
        '中国建设银行股份有限公司',
        '中国石油天然气股份有限公司',
        '中国石油化工股份有限公司',
        '国家电网有限公司',
        
        # 特殊案例
        '万科企业股份有限公司',
        '招商银行股份有限公司',
        '上海浦东发展银行股份有限公司',
        '华夏银行股份有限公司',
        
        # 明确的民营企业
        '中国平安保险(集团)股份有限公司',
        '腾讯控股有限公司',
        '阿里巴巴集团控股有限公司',
        
        # 模糊案例
        '中国恒大集团',
        '中国民生银行股份有限公司',
        '深圳市腾讯计算机系统有限公司'
    ]
    
    classifier = EnhancedCompanyNameClassifier()
    results = classifier.batch_classify(test_companies)
    
    # 统计结果
    total = len(results)
    high_confidence = sum(1 for r in results if r['confidence_level'] == 'high')
    medium_confidence = sum(1 for r in results if r['confidence_level'] == 'medium')
    low_confidence = sum(1 for r in results if r['confidence_level'] == 'low')
    
    soe_count = sum(1 for r in results if r['soe_classification'] == 1)
    private_count = sum(1 for r in results if r['soe_classification'] == 0)
    
    logger.info("\n" + "=" * 80)
    logger.info("📊 分类结果统计:")
    logger.info(f"   总测试数: {total}")
    logger.info(f"   国有企业: {soe_count} ({soe_count/total*100:.1f}%)")
    logger.info(f"   民营企业: {private_count} ({private_count/total*100:.1f}%)")
    logger.info(f"   高置信度: {high_confidence} ({high_confidence/total*100:.1f}%)")
    logger.info(f"   中置信度: {medium_confidence} ({medium_confidence/total*100:.1f}%)")
    logger.info(f"   低置信度: {low_confidence} ({low_confidence/total*100:.1f}%)")
    
    # 保存结果
    df = pd.DataFrame(results)
    df.to_csv('enhanced_company_classification_test.csv', index=False, encoding='utf-8-sig')
    
    logger.info(f"\n💾 测试结果已保存到: enhanced_company_classification_test.csv")
    
    return results

if __name__ == "__main__":
    test_results = test_enhanced_classifier()
    logger.info("🎉 增强分类器测试完成！")