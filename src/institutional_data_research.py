#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
机构数据源研究脚本
研究各大金融机构API，寻找11个指标的真实数据源
"""

import requests
import json
import pandas as pd
import time
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('institutional_research.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class InstitutionalDataResearcher:
    """机构数据源研究器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # 11个目标指标
        self.target_indicators = [
            'company_name',           # 公司名称
            'LnTA资产规模',           # 资产规模对数
            'Lev资产负债率',          # 资产负债率
            'Soe企业产权属性',        # 企业产权属性
            'CashFlow自由现金流',     # 自由现金流
            'First第一大股东比例',    # 第一大股东比例
            'Roa盈利能力',           # ROA盈利能力
            'DigiInno数字技术创新',   # 数字技术创新
            'Growth成长性',          # 成长性
            'Indratio独立董事占比'    # 独立董事占比
        ]
        
        # 数据源研究结果
        self.data_source_mapping = {}
    
    def test_eastmoney_apis(self, stock_code: str = "300950"):
        """测试东方财富各种API接口"""
        logger.info("=== 测试东方财富API ===")
        results = {}
        
        # 1. 基本行情数据
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/get?secid=0.{stock_code}&fields=f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f116,f117,f162,f163,f164,f168,f169,f170"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['basic_info'] = data.get('data', {})
                logger.info(f"✅ 基本行情数据: {len(results['basic_info'])} 个字段")
            else:
                logger.warning("❌ 基本行情数据获取失败")
        except Exception as e:
            logger.error(f"❌ 基本行情数据异常: {e}")
        
        # 2. 财务数据
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/fflow?lmt=0&klt=101&secid=0.{stock_code}&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['financial_flow'] = data.get('data', {})
                logger.info("✅ 资金流向数据获取成功")
            else:
                logger.warning("❌ 资金流向数据获取失败")
        except Exception as e:
            logger.error(f"❌ 资金流向数据异常: {e}")
        
        # 3. 财务报表数据
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/zcfzb?companyType=4&reportDateType=0&reportType=1&secid=0.{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['balance_sheet'] = data.get('data', {})
                logger.info("✅ 资产负债表数据获取成功")
            else:
                logger.warning("❌ 资产负债表数据获取失败")
        except Exception as e:
            logger.error(f"❌ 资产负债表数据异常: {e}")
        
        # 4. 利润表数据
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/lrb?companyType=4&reportDateType=0&reportType=1&secid=0.{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['income_statement'] = data.get('data', {})
                logger.info("✅ 利润表数据获取成功")
            else:
                logger.warning("❌ 利润表数据获取失败")
        except Exception as e:
            logger.error(f"❌ 利润表数据异常: {e}")
        
        # 5. 现金流量表数据
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/xjllb?companyType=4&reportDateType=0&reportType=1&secid=0.{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['cashflow_statement'] = data.get('data', {})
                logger.info("✅ 现金流量表数据获取成功")
            else:
                logger.warning("❌ 现金流量表数据获取失败")
        except Exception as e:
            logger.error(f"❌ 现金流量表数据异常: {e}")
        
        # 6. 股东信息
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/holder?secid=0.{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['shareholders'] = data.get('data', {})
                logger.info("✅ 股东信息获取成功")
            else:
                logger.warning("❌ 股东信息获取失败")
        except Exception as e:
            logger.error(f"❌ 股东信息异常: {e}")
        
        # 7. 公司概况
        try:
            url = f"http://push2.eastmoney.com/api/qt/stock/info?secid=0.{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['company_info'] = data.get('data', {})
                logger.info("✅ 公司概况获取成功")
            else:
                logger.warning("❌ 公司概况获取失败")
        except Exception as e:
            logger.error(f"❌ 公司概况异常: {e}")
        
        return results
    
    def test_sina_apis(self, stock_code: str = "300950"):
        """测试新浪财经API接口"""
        logger.info("=== 测试新浪财经API ===")
        results = {}
        
        # 1. 基本行情
        try:
            url = f"http://hq.sinajs.cn/list=sz{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200 and response.text:
                results['basic_quote'] = response.text
                logger.info("✅ 新浪基本行情获取成功")
            else:
                logger.warning("❌ 新浪基本行情获取失败")
        except Exception as e:
            logger.error(f"❌ 新浪基本行情异常: {e}")
        
        # 2. 财务数据
        try:
            url = f"http://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                results['financial_summary'] = len(response.text)
                logger.info("✅ 新浪财务摘要获取成功")
            else:
                logger.warning("❌ 新浪财务摘要获取失败")
        except Exception as e:
            logger.error(f"❌ 新浪财务摘要异常: {e}")
        
        return results
    
    def test_tencent_apis(self, stock_code: str = "300950"):
        """测试腾讯财经API接口"""
        logger.info("=== 测试腾讯财经API ===")
        results = {}
        
        # 1. 基本信息
        try:
            url = f"http://qt.gtimg.cn/q=sz{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200 and response.text:
                results['basic_info'] = response.text
                logger.info("✅ 腾讯基本信息获取成功")
            else:
                logger.warning("❌ 腾讯基本信息获取失败")
        except Exception as e:
            logger.error(f"❌ 腾讯基本信息异常: {e}")
        
        return results
    
    def test_netease_apis(self, stock_code: str = "300950"):
        """测试网易财经API接口"""
        logger.info("=== 测试网易财经API ===")
        results = {}
        
        # 1. 基本信息
        try:
            url = f"http://api.money.126.net/data/feed/0{stock_code}"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['basic_info'] = data
                logger.info("✅ 网易基本信息获取成功")
            else:
                logger.warning("❌ 网易基本信息获取失败")
        except Exception as e:
            logger.error(f"❌ 网易基本信息异常: {e}")
        
        return results
    
    def analyze_data_coverage(self, test_results: dict):
        """分析数据覆盖情况"""
        logger.info("=== 分析数据覆盖情况 ===")
        
        coverage_analysis = {
            'company_name': [],
            'total_assets': [],
            'total_debt': [],
            'debt_ratio': [],
            'net_profit': [],
            'roa': [],
            'free_cashflow': [],
            'shareholders': [],
            'ownership_type': [],
            'growth_indicators': [],
            'innovation_indicators': []
        }
        
        # 分析东方财富数据
        if 'eastmoney' in test_results:
            em_data = test_results['eastmoney']
            
            if 'basic_info' in em_data and em_data['basic_info']:
                coverage_analysis['company_name'].append('东方财富-基本信息')
            
            if 'balance_sheet' in em_data and em_data['balance_sheet']:
                coverage_analysis['total_assets'].append('东方财富-资产负债表')
                coverage_analysis['total_debt'].append('东方财富-资产负债表')
                coverage_analysis['debt_ratio'].append('东方财富-资产负债表')
            
            if 'income_statement' in em_data and em_data['income_statement']:
                coverage_analysis['net_profit'].append('东方财富-利润表')
                coverage_analysis['roa'].append('东方财富-利润表')
            
            if 'cashflow_statement' in em_data and em_data['cashflow_statement']:
                coverage_analysis['free_cashflow'].append('东方财富-现金流量表')
            
            if 'shareholders' in em_data and em_data['shareholders']:
                coverage_analysis['shareholders'].append('东方财富-股东信息')
                coverage_analysis['ownership_type'].append('东方财富-股东信息')
        
        # 输出分析结果
        for indicator, sources in coverage_analysis.items():
            if sources:
                logger.info(f"✅ {indicator}: {', '.join(sources)}")
            else:
                logger.warning(f"❌ {indicator}: 暂无可用数据源")
        
        return coverage_analysis
    
    def run_comprehensive_research(self):
        """运行综合研究"""
        logger.info("开始机构数据源综合研究...")
        
        test_stock = "300950"  # 使用德固特作为测试股票
        
        # 测试各个数据源
        results = {}
        
        # 东方财富
        results['eastmoney'] = self.test_eastmoney_apis(test_stock)
        time.sleep(2)
        
        # 新浪财经
        results['sina'] = self.test_sina_apis(test_stock)
        time.sleep(2)
        
        # 腾讯财经
        results['tencent'] = self.test_tencent_apis(test_stock)
        time.sleep(2)
        
        # 网易财经
        results['netease'] = self.test_netease_apis(test_stock)
        
        # 分析数据覆盖情况
        coverage = self.analyze_data_coverage(results)
        
        # 保存研究结果
        research_report = {
            'timestamp': datetime.now().isoformat(),
            'test_stock': test_stock,
            'api_test_results': results,
            'coverage_analysis': coverage,
            'target_indicators': self.target_indicators
        }
        
        with open('institutional_data_research_report.json', 'w', encoding='utf-8') as f:
            json.dump(research_report, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info("机构数据源研究完成，报告已保存到 institutional_data_research_report.json")
        
        return research_report

def main():
    """主函数"""
    researcher = InstitutionalDataResearcher()
    report = researcher.run_comprehensive_research()
    
    print("\n" + "="*50)
    print("机构数据源研究报告摘要")
    print("="*50)
    
    # 输出关键发现
    coverage = report['coverage_analysis']
    available_indicators = [k for k, v in coverage.items() if v]
    missing_indicators = [k for k, v in coverage.items() if not v]
    
    print(f"✅ 可获取指标 ({len(available_indicators)}个): {', '.join(available_indicators)}")
    print(f"❌ 缺失指标 ({len(missing_indicators)}个): {', '.join(missing_indicators)}")
    
    print(f"\n详细报告已保存到: institutional_data_research_report.json")

if __name__ == "__main__":
    main()