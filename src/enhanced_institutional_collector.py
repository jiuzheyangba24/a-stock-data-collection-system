#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
增强版机构数据收集器
深入挖掘各大金融机构的真实财务数据API
"""

import requests
import json
import pandas as pd
import time
import re
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import logging
from typing import Dict, List, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enhanced_institutional_collection.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnhancedInstitutionalCollector:
    """增强版机构数据收集器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'http://quote.eastmoney.com/',
            'Accept': 'application/json, text/plain, */*'
        })
    
    def get_eastmoney_financial_statements(self, stock_code: str) -> Dict:
        """获取东方财富财务报表数据"""
        logger.info(f"获取股票 {stock_code} 的东方财富财务报表数据")
        
        financial_data = {
            'total_assets': 0,
            'total_debt': 0,
            'net_profit': 0,
            'total_revenue': 0,
            'operating_cash_flow': 0,
            'shareholders_equity': 0,
            'current_assets': 0,
            'current_liabilities': 0
        }
        
        try:
            # 1. 资产负债表 - 使用更准确的API
            balance_sheet_url = f"https://emh5.eastmoney.com/api/CaiWuFenXi/GetZiChanFuZhaiBiao?type=0&code={stock_code}&market=0"
            response = self.session.get(balance_sheet_url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('Result') and len(data['Result']) > 0:
                    latest_data = data['Result'][0]  # 最新一期数据
                    
                    # 总资产
                    if 'ZongZiChan' in latest_data:
                        financial_data['total_assets'] = float(latest_data['ZongZiChan']) * 10000  # 万元转元
                    
                    # 总负债
                    if 'ZongFuZhai' in latest_data:
                        financial_data['total_debt'] = float(latest_data['ZongFuZhai']) * 10000
                    
                    # 股东权益
                    if 'GuDongQuanYi' in latest_data:
                        financial_data['shareholders_equity'] = float(latest_data['GuDongQuanYi']) * 10000
                    
                    logger.info(f"✅ 资产负债表数据获取成功: 总资产={financial_data['total_assets']}")
            
            time.sleep(1)
            
            # 2. 利润表
            income_url = f"https://emh5.eastmoney.com/api/CaiWuFenXi/GetLiRunBiao?type=0&code={stock_code}&market=0"
            response = self.session.get(income_url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('Result') and len(data['Result']) > 0:
                    latest_data = data['Result'][0]
                    
                    # 净利润
                    if 'JingLiRun' in latest_data:
                        financial_data['net_profit'] = float(latest_data['JingLiRun']) * 10000
                    
                    # 营业收入
                    if 'YingYeShouRu' in latest_data:
                        financial_data['total_revenue'] = float(latest_data['YingYeShouRu']) * 10000
                    
                    logger.info(f"✅ 利润表数据获取成功: 净利润={financial_data['net_profit']}")
            
            time.sleep(1)
            
            # 3. 现金流量表
            cashflow_url = f"https://emh5.eastmoney.com/api/CaiWuFenXi/GetXianJinLiuLiangBiao?type=0&code={stock_code}&market=0"
            response = self.session.get(cashflow_url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('Result') and len(data['Result']) > 0:
                    latest_data = data['Result'][0]
                    
                    # 经营活动现金流
                    if 'JingYingHuoDongXianJinLiuLiang' in latest_data:
                        financial_data['operating_cash_flow'] = float(latest_data['JingYingHuoDongXianJinLiuLiang']) * 10000
                    
                    logger.info(f"✅ 现金流量表数据获取成功: 经营现金流={financial_data['operating_cash_flow']}")
            
            return financial_data
            
        except Exception as e:
            logger.error(f"❌ 东方财富财务报表获取失败 {stock_code}: {e}")
            return financial_data
    
    def get_eastmoney_shareholder_info(self, stock_code: str) -> Dict:
        """获取东方财富股东信息"""
        logger.info(f"获取股票 {stock_code} 的股东信息")
        
        shareholder_info = {
            'first_shareholder_name': '',
            'first_shareholder_ratio': 0,
            'institutional_shareholders': [],
            'total_shareholders': 0
        }
        
        try:
            # 股东信息API
            url = f"https://emh5.eastmoney.com/api/GongSiGaiKuang/GetShiDaGuDong?code={stock_code}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('Result') and len(data['Result']) > 0:
                    shareholders = data['Result']
                    
                    # 第一大股东
                    if len(shareholders) > 0:
                        first_shareholder = shareholders[0]
                        shareholder_info['first_shareholder_name'] = first_shareholder.get('GuDongMingCheng', '')
                        shareholder_info['first_shareholder_ratio'] = float(first_shareholder.get('ChiGuBiLi', 0)) / 100
                    
                    # 机构股东统计
                    institutional_keywords = ['基金', '保险', '券商', '银行', '信托', '社保', '养老金', 'QFII']
                    for shareholder in shareholders:
                        name = shareholder.get('GuDongMingCheng', '')
                        if any(keyword in name for keyword in institutional_keywords):
                            shareholder_info['institutional_shareholders'].append({
                                'name': name,
                                'ratio': float(shareholder.get('ChiGuBiLi', 0)) / 100
                            })
                    
                    shareholder_info['total_shareholders'] = len(shareholders)
                    logger.info(f"✅ 股东信息获取成功: 第一大股东={shareholder_info['first_shareholder_name']}")
            
            return shareholder_info
            
        except Exception as e:
            logger.error(f"❌ 股东信息获取失败 {stock_code}: {e}")
            return shareholder_info
    
    def get_eastmoney_company_profile(self, stock_code: str) -> Dict:
        """获取东方财富公司概况"""
        logger.info(f"获取股票 {stock_code} 的公司概况")
        
        company_info = {
            'company_name': '',
            'industry': '',
            'main_business': '',
            'listing_date': '',
            'total_share_capital': 0,
            'circulating_shares': 0
        }
        
        try:
            # 公司概况API
            url = f"https://emh5.eastmoney.com/api/GongSiGaiKuang/GetJiBenZiLiao?code={stock_code}"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('Result'):
                    result = data['Result']
                    
                    company_info['company_name'] = result.get('GongSiMingCheng', '')
                    company_info['industry'] = result.get('SuoShuHangYe', '')
                    company_info['main_business'] = result.get('ZhuYingYeWu', '')
                    company_info['listing_date'] = result.get('ShangShiRiQi', '')
                    
                    logger.info(f"✅ 公司概况获取成功: {company_info['company_name']}")
            
            return company_info
            
        except Exception as e:
            logger.error(f"❌ 公司概况获取失败 {stock_code}: {e}")
            return company_info
    
    def get_sina_financial_data(self, stock_code: str) -> Dict:
        """获取新浪财经财务数据"""
        logger.info(f"获取股票 {stock_code} 的新浪财经数据")
        
        financial_data = {}
        
        try:
            # 新浪财务摘要页面
            url = f"http://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找财务数据表格
                tables = soup.find_all('table')
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            key = cells[0].get_text(strip=True)
                            value = cells[1].get_text(strip=True)
                            
                            # 解析关键财务指标
                            if '总资产' in key:
                                financial_data['total_assets'] = self._parse_financial_value(value)
                            elif '净资产' in key:
                                financial_data['shareholders_equity'] = self._parse_financial_value(value)
                            elif '营业收入' in key:
                                financial_data['total_revenue'] = self._parse_financial_value(value)
                            elif '净利润' in key:
                                financial_data['net_profit'] = self._parse_financial_value(value)
                
                logger.info(f"✅ 新浪财务数据获取成功")
            
            return financial_data
            
        except Exception as e:
            logger.error(f"❌ 新浪财务数据获取失败 {stock_code}: {e}")
            return financial_data
    
    def _parse_financial_value(self, value_str: str) -> float:
        """解析财务数值"""
        try:
            # 移除非数字字符，保留数字、小数点、负号
            clean_value = re.sub(r'[^\d.-]', '', value_str)
            if clean_value:
                value = float(clean_value)
                
                # 处理单位转换
                if '万' in value_str:
                    value *= 10000
                elif '亿' in value_str:
                    value *= 100000000
                
                return value
            return 0
        except:
            return 0
    
    def calculate_institutional_indicators(self, stock_code: str) -> Dict:
        """基于机构真实数据计算11个指标"""
        logger.info(f"开始收集股票 {stock_code} 的机构数据")
        
        # 获取各类机构数据
        financial_data = self.get_eastmoney_financial_statements(stock_code)
        shareholder_info = self.get_eastmoney_shareholder_info(stock_code)
        company_info = self.get_eastmoney_company_profile(stock_code)
        
        # 如果东方财富数据不完整，补充新浪数据
        if financial_data['total_assets'] == 0:
            sina_data = self.get_sina_financial_data(stock_code)
            for key, value in sina_data.items():
                if value > 0 and financial_data.get(key, 0) == 0:
                    financial_data[key] = value
        
        # 计算11个指标
        result = {
            'code': stock_code,
            'company_name': company_info.get('company_name', f'股票{stock_code}')
        }
        
        try:
            # 1. LnTA资产规模 (基于真实总资产)
            if financial_data.get('total_assets', 0) > 0:
                import math
                result['LnTA资产规模'] = round(math.log(financial_data['total_assets']), 4)
                logger.info(f"✅ LnTA资产规模: {result['LnTA资产规模']} (基于真实总资产)")
            else:
                result['LnTA资产规模'] = 0
                logger.warning(f"❌ LnTA资产规模: 无法获取真实总资产数据")
            
            # 2. Lev资产负债率 (基于真实财务数据)
            if financial_data.get('total_assets', 0) > 0 and financial_data.get('total_debt', 0) > 0:
                result['Lev资产负债率'] = round(financial_data['total_debt'] / financial_data['total_assets'], 4)
                logger.info(f"✅ Lev资产负债率: {result['Lev资产负债率']} (基于真实财务数据)")
            else:
                result['Lev资产负债率'] = 0
                logger.warning(f"❌ Lev资产负债率: 无法获取真实负债数据")
            
            # 3. Soe企业产权属性 (基于真实股东信息)
            shareholder_name = shareholder_info.get('first_shareholder_name', '')
            state_keywords = ['国资', '国有', '政府', '财政', '社保', '中央', '省政府', '市政府', '国务院']
            if any(keyword in shareholder_name for keyword in state_keywords):
                result['Soe企业产权属性'] = 1
                logger.info(f"✅ Soe企业产权属性: 1 (国有，基于股东: {shareholder_name})")
            else:
                result['Soe企业产权属性'] = 0
                logger.info(f"✅ Soe企业产权属性: 0 (非国有，基于股东: {shareholder_name})")
            
            # 4. CashFlow自由现金流 (基于真实现金流数据)
            result['CashFlow自由现金流'] = financial_data.get('operating_cash_flow', 0)
            if result['CashFlow自由现金流'] > 0:
                logger.info(f"✅ CashFlow自由现金流: {result['CashFlow自由现金流']} (基于真实现金流)")
            else:
                logger.warning(f"❌ CashFlow自由现金流: 无法获取真实现金流数据")
            
            # 5. First第一大股东比例 (基于真实股东数据)
            result['First第一大股东比例'] = shareholder_info.get('first_shareholder_ratio', 0)
            if result['First第一大股东比例'] > 0:
                logger.info(f"✅ First第一大股东比例: {result['First第一大股东比例']} (基于真实股东数据)")
            else:
                logger.warning(f"❌ First第一大股东比例: 无法获取真实股东数据")
            
            # 6. Roa盈利能力 (基于真实净利润和总资产)
            if financial_data.get('total_assets', 0) > 0 and financial_data.get('net_profit', 0) > 0:
                result['Roa盈利能力'] = round(financial_data['net_profit'] / financial_data['total_assets'], 4)
                logger.info(f"✅ Roa盈利能力: {result['Roa盈利能力']} (基于真实财务数据)")
            else:
                result['Roa盈利能力'] = 0
                logger.warning(f"❌ Roa盈利能力: 无法获取真实净利润或总资产数据")
            
            # 7. DigiInno数字技术创新 (基于公司名称和行业)
            company_name = result['company_name']
            industry = company_info.get('industry', '')
            tech_keywords = ['科技', '软件', '信息', '数据', '智能', '网络', '电子', '通信', '互联网', '人工智能', '大数据']
            
            tech_score = 0
            for keyword in tech_keywords:
                if keyword in company_name or keyword in industry:
                    tech_score += 0.1
            
            result['DigiInno数字技术创新'] = min(tech_score, 1.0)  # 最大值为1
            logger.info(f"✅ DigiInno数字技术创新: {result['DigiInno数字技术创新']} (基于公司名称和行业)")
            
            # 8. Growth成长性 (基于真实营收增长率，暂时设为0等待更多数据)
            result['Growth成长性'] = 0
            logger.warning(f"❌ Growth成长性: 需要历史数据计算增长率")
            
            # 9. Indratio独立董事占比 (需要治理结构数据，暂时设为0)
            result['Indratio独立董事占比'] = 0
            logger.warning(f"❌ Indratio独立董事占比: 需要公司治理数据")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ 指标计算失败 {stock_code}: {e}")
            return result

def main():
    """测试机构数据收集"""
    collector = EnhancedInstitutionalCollector()
    
    # 测试几只股票
    test_stocks = ["300950", "301323", "301071"]
    
    results = []
    for stock_code in test_stocks:
        logger.info(f"\n{'='*50}")
        logger.info(f"测试股票: {stock_code}")
        logger.info(f"{'='*50}")
        
        result = collector.calculate_institutional_indicators(stock_code)
        results.append(result)
        
        time.sleep(3)  # 避免请求过于频繁
    
    # 保存结果
    df = pd.DataFrame(results)
    df.to_csv('institutional_data_test.csv', index=False, encoding='utf-8-sig')
    
    print("\n" + "="*60)
    print("机构真实数据收集测试结果")
    print("="*60)
    print(df.to_string(index=False))
    print(f"\n结果已保存到: institutional_data_test.csv")

if __name__ == "__main__":
    main()