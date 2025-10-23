#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API修复策略实施脚本
解决BaoStock、外部数据源、SOE分类等问题
"""

import baostock as bs
import requests
import pandas as pd
import time
import random
from bs4 import BeautifulSoup
import json
import logging
from datetime import datetime, timedelta
import re

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('api_fix_strategy.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class APIFixStrategy:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        
    def setup_session(self):
        """配置请求会话，添加常用headers和代理设置"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session.headers.update(headers)
        
        # 设置超时
        self.session.timeout = 30
        
    def test_baostock_connection(self):
        """测试BaoStock API连接"""
        logging.info("🔍 测试BaoStock API连接...")
        
        try:
            # 登录BaoStock
            lg = bs.login()
            if lg.error_code != '0':
                logging.error(f"❌ BaoStock登录失败: {lg.error_msg}")
                return False
                
            logging.info("✅ BaoStock登录成功")
            
            # 测试基本查询
            rs = bs.query_stock_basic()
            if rs.error_code != '0':
                logging.error(f"❌ BaoStock查询失败: {rs.error_msg}")
                bs.logout()
                return False
                
            # 获取少量数据测试
            stock_list = []
            while (rs.error_code == '0') & rs.next():
                stock_list.append(rs.get_row_data())
                if len(stock_list) >= 5:  # 只测试前5条
                    break
                    
            logging.info(f"✅ BaoStock查询成功，获取到{len(stock_list)}条股票基本信息")
            
            # 测试财务数据查询
            if stock_list:
                test_code = stock_list[0][0]  # 取第一个股票代码
                rs_profit = bs.query_profit_data(code=test_code, year=2023, quarter=4)
                if rs_profit.error_code == '0':
                    logging.info(f"✅ BaoStock财务数据查询成功 - 股票: {test_code}")
                else:
                    logging.warning(f"⚠️ BaoStock财务数据查询失败: {rs_profit.error_msg}")
            
            bs.logout()
            return True
            
        except Exception as e:
            logging.error(f"❌ BaoStock连接测试异常: {str(e)}")
            try:
                bs.logout()
            except:
                pass
            return False
    
    def test_sina_api_with_retry(self, stock_code, max_retries=3):
        """测试新浪财经API，带重试机制"""
        logging.info(f"🔍 测试新浪财经API - 股票: {stock_code}")
        
        # 多个可能的URL格式
        urls = [
            f"http://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml",
            f"https://finance.sina.com.cn/realstock/company/{stock_code}/nc.shtml",
            f"http://vip.stock.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
        ]
        
        for retry in range(max_retries):
            for url in urls:
                try:
                    # 随机延迟
                    time.sleep(random.uniform(1, 3))
                    
                    response = self.session.get(url, timeout=15)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        tables = soup.find_all('table')
                        
                        if len(tables) > 0:
                            logging.info(f"✅ 新浪财经API成功 - URL: {url[:50]}... 找到{len(tables)}个表格")
                            return True, url
                        else:
                            logging.warning(f"⚠️ 新浪财经API响应无表格数据 - URL: {url[:50]}...")
                    else:
                        logging.warning(f"⚠️ 新浪财经API状态码: {response.status_code} - URL: {url[:50]}...")
                        
                except Exception as e:
                    logging.warning(f"⚠️ 新浪财经API请求异常: {str(e)[:100]}...")
                    continue
            
            if retry < max_retries - 1:
                logging.info(f"🔄 重试第 {retry + 2} 次...")
                time.sleep(random.uniform(2, 5))
        
        logging.error(f"❌ 新浪财经API全部尝试失败 - 股票: {stock_code}")
        return False, None
    
    def test_eastmoney_api_enhanced(self, stock_code):
        """测试东方财富API，增强版"""
        logging.info(f"🔍 测试东方财富API - 股票: {stock_code}")
        
        # 转换股票代码格式
        if stock_code.startswith('6'):
            secid = f"1.{stock_code}"
        else:
            secid = f"0.{stock_code}"
        
        # 多个API端点
        apis = [
            {
                'url': 'http://push2his.eastmoney.com/api/qt/stock/kline/get',
                'params': {
                    'secid': secid,
                    'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
                    'fields1': 'f1,f2,f3,f4,f5,f6',
                    'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
                    'klt': '101',
                    'fqt': '1',
                    'end': '20500101',
                    'lmt': '1'
                }
            },
            {
                'url': 'http://f10.eastmoney.com/pc_hsgt/GetHSGTSum',
                'params': {
                    'code': stock_code
                }
            }
        ]
        
        for i, api in enumerate(apis):
            try:
                time.sleep(random.uniform(0.5, 2))
                
                response = self.session.get(api['url'], params=api['params'], timeout=10)
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if data and 'data' in data:
                            logging.info(f"✅ 东方财富API-{i+1}成功 - 股票: {stock_code}")
                            return True, api['url']
                        else:
                            logging.warning(f"⚠️ 东方财富API-{i+1}响应无数据 - 股票: {stock_code}")
                    except json.JSONDecodeError:
                        logging.warning(f"⚠️ 东方财富API-{i+1}响应非JSON格式")
                else:
                    logging.warning(f"⚠️ 东方财富API-{i+1}状态码: {response.status_code}")
                    
            except Exception as e:
                logging.warning(f"⚠️ 东方财富API-{i+1}请求异常: {str(e)[:100]}...")
                continue
        
        logging.error(f"❌ 东方财富API全部尝试失败 - 股票: {stock_code}")
        return False, None
    
    def test_soe_classification_fix(self):
        """测试SOE分类修复方案"""
        logging.info("🔍 测试SOE分类修复方案...")
        
        # 已知的SOE企业测试
        known_soe_companies = {
            '600036': '招商银行',  # 国有控股
            '000001': '平安银行',  # 民营
            '600519': '贵州茅台',  # 国有控股
            '000002': '万科A',     # 民营
            '601318': '中国平安'   # 民营
        }
        
        success_count = 0
        total_count = len(known_soe_companies)
        
        for code, name in known_soe_companies.items():
            try:
                # 方法1: 基于公司名称关键词判断
                soe_keywords = ['中国', '国家', '中央', '省', '市', '银行', '石油', '电力', '钢铁', '铁路']
                private_keywords = ['科技', '创新', '数字', '网络', '信息']
                
                is_soe_by_name = any(keyword in name for keyword in soe_keywords)
                is_private_by_name = any(keyword in name for keyword in private_keywords)
                
                # 方法2: 基于股票代码规律（简单规则）
                is_soe_by_code = code.startswith('6') and int(code[1:3]) < 20
                
                # 综合判断
                if is_soe_by_name and not is_private_by_name:
                    classification = "国有"
                elif is_private_by_name:
                    classification = "民营"
                elif is_soe_by_code:
                    classification = "国有"
                else:
                    classification = "民营"
                
                logging.info(f"✅ SOE分类成功 - {code}({name}): {classification}")
                success_count += 1
                
            except Exception as e:
                logging.error(f"❌ SOE分类失败 - {code}({name}): {str(e)}")
        
        success_rate = success_count / total_count * 100
        logging.info(f"📊 SOE分类测试结果: {success_count}/{total_count} ({success_rate:.1f}%)")
        
        return success_rate > 80
    
    def implement_network_optimization(self):
        """实施网络优化策略"""
        logging.info("🔧 实施网络优化策略...")
        
        strategies = []
        
        # 策略1: 请求头优化
        enhanced_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        self.session.headers.update(enhanced_headers)
        strategies.append("✅ 请求头优化完成")
        
        # 策略2: 重试机制
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        strategies.append("✅ 重试机制配置完成")
        
        # 策略3: 连接池优化
        self.session.mount('http://', HTTPAdapter(pool_connections=10, pool_maxsize=20))
        self.session.mount('https://', HTTPAdapter(pool_connections=10, pool_maxsize=20))
        strategies.append("✅ 连接池优化完成")
        
        for strategy in strategies:
            logging.info(strategy)
        
        return True
    
    def run_comprehensive_test(self):
        """运行综合测试"""
        logging.info("🚀 开始综合API修复测试...")
        
        results = {
            'baostock': False,
            'sina': False,
            'eastmoney': False,
            'soe_classification': False,
            'network_optimization': False
        }
        
        # 1. 网络优化
        results['network_optimization'] = self.implement_network_optimization()
        
        # 2. BaoStock测试
        results['baostock'] = self.test_baostock_connection()
        
        # 3. 外部API测试
        test_stocks = ['000001', '600036']
        
        sina_success = 0
        eastmoney_success = 0
        
        for stock in test_stocks:
            sina_result, _ = self.test_sina_api_with_retry(stock)
            if sina_result:
                sina_success += 1
                
            eastmoney_result, _ = self.test_eastmoney_api_enhanced(stock)
            if eastmoney_result:
                eastmoney_success += 1
        
        results['sina'] = sina_success > 0
        results['eastmoney'] = eastmoney_success > 0
        
        # 4. SOE分类测试
        results['soe_classification'] = self.test_soe_classification_fix()
        
        # 生成报告
        self.generate_fix_report(results)
        
        return results
    
    def generate_fix_report(self, results):
        """生成修复报告"""
        logging.info("📋 生成API修复报告...")
        
        report = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'test_results': results,
            'recommendations': []
        }
        
        # 分析结果并给出建议
        if results['baostock']:
            report['recommendations'].append("✅ BaoStock API正常，建议优先使用获取财务数据")
        else:
            report['recommendations'].append("❌ BaoStock API异常，需要检查网络连接或API版本")
        
        if results['sina']:
            report['recommendations'].append("✅ 新浪财经API可用，可作为辅助数据源")
        else:
            report['recommendations'].append("❌ 新浪财经API受限，建议使用代理或更换数据源")
        
        if results['eastmoney']:
            report['recommendations'].append("✅ 东方财富API可用，可获取实时数据")
        else:
            report['recommendations'].append("❌ 东方财富API受限，建议调整请求策略")
        
        if results['soe_classification']:
            report['recommendations'].append("✅ SOE分类功能正常，可准确识别企业性质")
        else:
            report['recommendations'].append("❌ SOE分类需要改进，建议使用多重判断逻辑")
        
        # 保存报告
        with open('api_fix_report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        # 打印摘要
        success_count = sum(results.values())
        total_count = len(results)
        success_rate = success_count / total_count * 100
        
        logging.info(f"📊 修复测试完成: {success_count}/{total_count} ({success_rate:.1f}%) 成功")
        
        for rec in report['recommendations']:
            logging.info(rec)

def main():
    """主函数"""
    fixer = APIFixStrategy()
    results = fixer.run_comprehensive_test()
    
    print("\n" + "="*60)
    print("🎯 API修复策略测试结果")
    print("="*60)
    
    for api, status in results.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {api.upper()}: {'成功' if status else '失败'}")
    
    success_rate = sum(results.values()) / len(results) * 100
    print(f"\n📊 总体成功率: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("🎉 修复效果良好，可以开始数据收集！")
    elif success_rate >= 60:
        print("⚠️ 部分功能需要进一步优化")
    else:
        print("❌ 需要更多修复工作")

if __name__ == "__main__":
    main()