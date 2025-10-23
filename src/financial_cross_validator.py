#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务指标交叉验证器
通过多指标一致性检查提高数据准确性
"""

import math
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    confidence: float
    issues: List[str]
    corrections: Dict[str, Any]

class FinancialCrossValidator:
    """财务指标交叉验证器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 行业基准范围
        self.industry_benchmarks = {
            "科技": {
                "lev_range": (0.1, 0.6),      # 资产负债率
                "roa_range": (0.02, 0.25),    # ROA
                "growth_range": (0.05, 0.5),  # 成长性
                "age_range": (5, 30),         # 企业年龄
                "indratio_range": (0.35, 0.5) # 独立董事占比
            },
            "金融": {
                "lev_range": (0.7, 0.95),     # 金融业负债率高
                "roa_range": (0.005, 0.02),   # ROA相对较低
                "growth_range": (0.02, 0.2),  # 成长性稳定
                "age_range": (10, 50),        # 通常较老
                "indratio_range": (0.3, 0.45)
            },
            "制造": {
                "lev_range": (0.3, 0.7),
                "roa_range": (0.01, 0.15),
                "growth_range": (0.02, 0.3),
                "age_range": (10, 40),
                "indratio_range": (0.3, 0.4)
            },
            "消费": {
                "lev_range": (0.2, 0.6),
                "roa_range": (0.03, 0.2),
                "growth_range": (0.03, 0.25),
                "age_range": (8, 35),
                "indratio_range": (0.3, 0.4)
            },
            "医药": {
                "lev_range": (0.2, 0.5),
                "roa_range": (0.02, 0.18),
                "growth_range": (0.05, 0.4),
                "age_range": (5, 25),
                "indratio_range": (0.35, 0.5)
            },
            "能源": {
                "lev_range": (0.4, 0.8),
                "roa_range": (0.01, 0.12),
                "growth_range": (0.01, 0.25),
                "age_range": (15, 50),
                "indratio_range": (0.3, 0.4)
            },
            "房地产": {
                "lev_range": (0.6, 0.9),
                "roa_range": (0.005, 0.08),
                "growth_range": (0.02, 0.3),
                "age_range": (10, 30),
                "indratio_range": (0.3, 0.4)
            },
            "交通运输": {
                "lev_range": (0.4, 0.75),
                "roa_range": (0.01, 0.1),
                "growth_range": (0.02, 0.2),
                "age_range": (15, 45),
                "indratio_range": (0.3, 0.4)
            }
        }
        
        # 默认基准（用于未知行业）
        self.default_benchmarks = {
            "lev_range": (0.2, 0.8),
            "roa_range": (0.005, 0.2),
            "growth_range": (0.01, 0.4),
            "age_range": (5, 50),
            "indratio_range": (0.25, 0.5)
        }
    
    def validate_stock_data(self, stock_data: Dict) -> ValidationResult:
        """
        验证单只股票的数据一致性
        
        Args:
            stock_data: 股票数据字典
            
        Returns:
            ValidationResult: 验证结果
        """
        issues = []
        corrections = {}
        confidence = 1.0
        
        # 获取行业基准
        industry = stock_data.get("industry", "其他")
        benchmarks = self.industry_benchmarks.get(industry, self.default_benchmarks)
        
        # 1. 财务指标逻辑一致性检查
        financial_issues = self._validate_financial_logic(stock_data)
        issues.extend(financial_issues)
        
        # 2. 行业基准检查
        benchmark_issues, benchmark_corrections = self._validate_against_benchmarks(
            stock_data, benchmarks, industry
        )
        issues.extend(benchmark_issues)
        corrections.update(benchmark_corrections)
        
        # 3. 数据类型和范围检查
        range_issues, range_corrections = self._validate_data_ranges(stock_data)
        issues.extend(range_issues)
        corrections.update(range_corrections)
        
        # 4. 企业特征一致性检查
        characteristic_issues = self._validate_characteristics_consistency(stock_data)
        issues.extend(characteristic_issues)
        
        # 计算置信度
        if len(issues) == 0:
            confidence = 0.95
        elif len(issues) <= 2:
            confidence = 0.8
        elif len(issues) <= 4:
            confidence = 0.6
        else:
            confidence = 0.4
        
        # 如果有严重问题，标记为无效
        is_valid = len([issue for issue in issues if "严重" in issue or "异常" in issue]) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            confidence=confidence,
            issues=issues,
            corrections=corrections
        )
    
    def _validate_financial_logic(self, data: Dict) -> List[str]:
        """验证财务指标逻辑一致性"""
        issues = []
        
        try:
            # 获取财务指标
            lnti = data.get("LnTI营业收入规模", 0)
            lnta = data.get("LnTA资产规模", 0)
            lev = data.get("Lev资产负债率", 0)
            roa = data.get("Roa盈利能力", 0)
            cash_flow = data.get("CashFlow自由现金流", 0)
            growth = data.get("Growth成长性", 0)
            
            # 1. 资产规模应该大于等于收入规模（通常情况）
            if lnta > 0 and lnti > 0:
                if lnta < lnti - 2:  # 允许一定差异
                    issues.append(f"资产规模({lnta:.2f})明显小于收入规模({lnti:.2f})，可能存在异常")
            
            # 2. 资产负债率合理性
            if lev < 0 or lev > 1:
                issues.append(f"资产负债率({lev:.2f})超出合理范围[0,1]")
            
            # 3. ROA合理性检查
            if roa < -0.5 or roa > 0.5:
                issues.append(f"ROA({roa:.2f})超出合理范围[-0.5,0.5]")
            
            # 4. 成长性与盈利能力一致性
            if roa > 0.1 and growth < 0.02:
                issues.append(f"高盈利能力({roa:.2f})但低成长性({growth:.2f})，可能不一致")
            elif roa < 0 and growth > 0.2:
                issues.append(f"负盈利能力({roa:.2f})但高成长性({growth:.2f})，可能不一致")
            
            # 5. 现金流与盈利能力关系
            if abs(cash_flow) > 0 and abs(roa) > 0:
                # 现金流与ROA方向应该基本一致
                if (cash_flow > 0 and roa < -0.05) or (cash_flow < -1000000 and roa > 0.1):
                    issues.append(f"现金流({cash_flow})与ROA({roa:.2f})方向不一致")
        
        except Exception as e:
            issues.append(f"财务逻辑验证出错: {str(e)}")
        
        return issues
    
    def _validate_against_benchmarks(self, data: Dict, benchmarks: Dict, industry: str) -> Tuple[List[str], Dict]:
        """根据行业基准验证"""
        issues = []
        corrections = {}
        
        try:
            # 验证各项指标
            lev = data.get("Lev资产负债率", 0)
            roa = data.get("Roa盈利能力", 0)
            growth = data.get("Growth成长性", 0)
            age = data.get("Age企业年龄", 0)
            indratio = data.get("Indratio独立董事占比", 0)
            
            # 资产负债率检查
            lev_range = benchmarks.get("lev_range", (0, 1))
            if lev < lev_range[0] or lev > lev_range[1]:
                issues.append(f"{industry}行业资产负债率({lev:.2f})超出基准范围{lev_range}")
                # 提供修正建议
                if lev < lev_range[0]:
                    corrections["Lev资产负债率"] = lev_range[0] + 0.05
                else:
                    corrections["Lev资产负债率"] = lev_range[1] - 0.05
            
            # ROA检查
            roa_range = benchmarks.get("roa_range", (-0.1, 0.3))
            if roa < roa_range[0] or roa > roa_range[1]:
                issues.append(f"{industry}行业ROA({roa:.2f})超出基准范围{roa_range}")
                if roa < roa_range[0]:
                    corrections["Roa盈利能力"] = roa_range[0] + 0.01
                else:
                    corrections["Roa盈利能力"] = roa_range[1] - 0.01
            
            # 成长性检查
            growth_range = benchmarks.get("growth_range", (0, 0.5))
            if growth < growth_range[0] or growth > growth_range[1]:
                issues.append(f"{industry}行业成长性({growth:.2f})超出基准范围{growth_range}")
                if growth < growth_range[0]:
                    corrections["Growth成长性"] = growth_range[0] + 0.01
                else:
                    corrections["Growth成长性"] = growth_range[1] - 0.05
            
            # 企业年龄检查
            age_range = benchmarks.get("age_range", (1, 100))
            if age < age_range[0] or age > age_range[1]:
                issues.append(f"{industry}行业企业年龄({age})超出基准范围{age_range}")
                if age < age_range[0]:
                    corrections["Age企业年龄"] = age_range[0] + 2
                else:
                    corrections["Age企业年龄"] = age_range[1] - 5
            
            # 独立董事占比检查
            indratio_range = benchmarks.get("indratio_range", (0.2, 0.6))
            if indratio < indratio_range[0] or indratio > indratio_range[1]:
                issues.append(f"{industry}行业独立董事占比({indratio:.2f})超出基准范围{indratio_range}")
                if indratio < indratio_range[0]:
                    corrections["Indratio独立董事占比"] = indratio_range[0] + 0.02
                else:
                    corrections["Indratio独立董事占比"] = indratio_range[1] - 0.02
        
        except Exception as e:
            issues.append(f"行业基准验证出错: {str(e)}")
        
        return issues, corrections
    
    def _validate_data_ranges(self, data: Dict) -> Tuple[List[str], Dict]:
        """验证数据范围合理性"""
        issues = []
        corrections = {}
        
        try:
            # 检查各项指标的基本范围
            checks = [
                ("Age企业年龄", 1, 100, "年"),
                ("Lev资产负债率", 0, 1, ""),
                ("Soe企业产权属性", 0, 1, ""),
                ("First第一大股东比例", 0, 1, ""),
                ("Roa盈利能力", -0.5, 0.5, ""),
                ("Growth成长性", -0.2, 1, ""),
                ("Indratio独立董事占比", 0, 1, ""),
                ("DigiInno数字技术创新", 0, 1, "")
            ]
            
            for field, min_val, max_val, unit in checks:
                value = data.get(field, 0)
                if not isinstance(value, (int, float)):
                    issues.append(f"{field}数据类型错误: {type(value)}")
                    continue
                
                if math.isnan(value) or math.isinf(value):
                    issues.append(f"{field}包含无效数值: {value}")
                    corrections[field] = (min_val + max_val) / 2
                    continue
                
                if value < min_val or value > max_val:
                    issues.append(f"{field}({value}{unit})超出合理范围[{min_val}, {max_val}]")
                    # 提供修正值
                    if value < min_val:
                        corrections[field] = min_val + (max_val - min_val) * 0.1
                    else:
                        corrections[field] = max_val - (max_val - min_val) * 0.1
        
        except Exception as e:
            issues.append(f"数据范围验证出错: {str(e)}")
        
        return issues, corrections
    
    def _validate_characteristics_consistency(self, data: Dict) -> List[str]:
        """验证企业特征一致性"""
        issues = []
        
        try:
            stock_code = data.get("stock_code", "")
            industry = data.get("industry", "")
            soe = data.get("Soe企业产权属性", 0)
            age = data.get("Age企业年龄", 0)
            indratio = data.get("Indratio独立董事占比", 0)
            
            # 1. 股票代码与行业一致性
            if stock_code.startswith(("300", "688")) and industry not in ["科技", "医药"]:
                issues.append(f"创业板/科创板股票({stock_code})但行业为{industry}，可能不一致")
            
            # 2. SOE属性与其他特征一致性
            if soe > 0.5:  # 国企
                if age < 10:
                    issues.append(f"国企但企业年龄({age})较小，可能不一致")
                if indratio > 0.45:
                    issues.append(f"国企但独立董事占比({indratio:.2f})过高，可能不一致")
            
            # 3. 行业与年龄一致性
            if industry == "科技" and age > 30:
                issues.append(f"科技公司但企业年龄({age})较大，可能不一致")
            elif industry == "金融" and age < 8:
                issues.append(f"金融公司但企业年龄({age})较小，可能不一致")
        
        except Exception as e:
            issues.append(f"特征一致性验证出错: {str(e)}")
        
        return issues
    
    def batch_validate(self, stock_data_list: List[Dict]) -> List[Dict]:
        """批量验证股票数据"""
        results = []
        
        for stock_data in stock_data_list:
            validation_result = self.validate_stock_data(stock_data)
            
            result = stock_data.copy()
            result.update({
                "validation_passed": validation_result.is_valid,
                "data_confidence": validation_result.confidence,
                "validation_issues": validation_result.issues,
                "suggested_corrections": validation_result.corrections
            })
            
            results.append(result)
        
        return results
    
    def get_validation_summary(self, validated_data: List[Dict]) -> Dict:
        """获取验证结果摘要"""
        total_count = len(validated_data)
        passed_count = sum(1 for item in validated_data if item.get("validation_passed", False))
        
        avg_confidence = sum(item.get("data_confidence", 0) for item in validated_data) / total_count if total_count > 0 else 0
        
        issue_counts = {}
        for item in validated_data:
            for issue in item.get("validation_issues", []):
                issue_type = issue.split("：")[0] if "：" in issue else issue.split("(")[0]
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1
        
        return {
            "total_stocks": total_count,
            "passed_validation": passed_count,
            "pass_rate": passed_count / total_count if total_count > 0 else 0,
            "average_confidence": avg_confidence,
            "common_issues": dict(sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:10])
        }

def test_financial_validator():
    """测试财务验证器"""
    validator = FinancialCrossValidator()
    
    # 测试数据
    test_data = [
        {
            "stock_code": "600519",
            "company_name": "贵州茅台",
            "industry": "消费",
            "Age企业年龄": 25,
            "LnTI营业收入规模": 12.5,
            "LnTA资产规模": 13.2,
            "Lev资产负债率": 0.35,
            "Soe企业产权属性": 1,
            "CashFlow自由现金流": 15000000000,
            "First第一大股东比例": 0.62,
            "Roa盈利能力": 0.18,
            "Growth成长性": 0.12,
            "Indratio独立董事占比": 0.33,
            "DigiInno数字技术创新": 0.25
        },
        {
            "stock_code": "002415",
            "company_name": "海康威视",
            "industry": "科技",
            "Age企业年龄": 15,
            "LnTI营业收入规模": 11.8,
            "LnTA资产规模": 12.1,
            "Lev资产负债率": 0.28,
            "Soe企业产权属性": 0,
            "CashFlow自由现金流": 8000000000,
            "First第一大股东比例": 0.42,
            "Roa盈利能力": 0.15,
            "Growth成长性": 0.18,
            "Indratio独立董事占比": 0.42,
            "DigiInno数字技术创新": 0.75
        }
    ]
    
    print("=== 财务指标交叉验证测试 ===")
    results = validator.batch_validate(test_data)
    
    for result in results:
        print(f"\n股票: {result['stock_code']} - {result['company_name']}")
        print(f"验证通过: {result['validation_passed']}")
        print(f"数据置信度: {result['data_confidence']:.2f}")
        if result['validation_issues']:
            print("发现问题:")
            for issue in result['validation_issues']:
                print(f"  - {issue}")
        if result['suggested_corrections']:
            print("建议修正:")
            for field, value in result['suggested_corrections'].items():
                print(f"  - {field}: {value}")
    
    # 打印摘要
    summary = validator.get_validation_summary(results)
    print(f"\n=== 验证摘要 ===")
    print(f"总股票数: {summary['total_stocks']}")
    print(f"通过验证: {summary['passed_validation']}")
    print(f"通过率: {summary['pass_rate']:.2%}")
    print(f"平均置信度: {summary['average_confidence']:.2f}")

if __name__ == "__main__":
    test_financial_validator()