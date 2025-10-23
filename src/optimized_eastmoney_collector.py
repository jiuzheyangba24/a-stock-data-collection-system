#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化的东方财富数据收集器
基于API测试结果，使用最可靠的接口获取股东信息
"""

import logging
import requests
import json
import time
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import pandas as pd

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('optimized_eastmoney_collector.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class OptimizedEastmoneyCollector:
    """优化的东方财富数据收集器"""
    
    def __init__(self):
        """初始化收集器"""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Referer': 'http://quote.eastmoney.com/'
        })
        
        # 基于测试结果的API配置（按可靠性排序）
        self.api_configs = [
            {
                'name': 'push2_stock_info',
                'url': 'http://push2.eastmoney.com/api/qt/stock/get',
                'type': 'basic_info',
                'reliability': 'high'
            },
            {
                'name': 'clist_basic',
                'url': 'http://80.push2.eastmoney.com/api/qt/clist/get',
                'type': 'market_data',
                'reliability': 'medium'
            },
            {
                'name': 'web_scraping',
                'url': 'http://f10.eastmoney.com/ShareholderResearch/ShareholderResearchAjax',
                'type': 'shareholder_info',
                'reliability': 'medium'
            }
        ]
        
        # 请求控制
        self.request_delay = 1.5
        self.last_request_time = 0
        self.max_retries = 3
    
    def _make_request(self, url: str, params: Dict = None, method: str = 'GET', 
                     retries: int = None) -> Optional[Dict]:
        """发送HTTP请求，带重试和频率控制"""
        if retries is None:
            retries = self.max_retries
        
        # 控制请求频率
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.request_delay:
            time.sleep(self.request_delay - time_since_last)
        
        for attempt in range(retries):
            try:
                if method.upper() == 'GET':
                    response = self.session.get(url, params=params, timeout=20)
                else:
                    response = self.session.post(url, data=params, timeout=20)
                
                self.last_request_time = time.time()
                
                if response.status_code == 200:
                    if response.text.strip():
                        try:
                            return response.json()
                        except json.JSONDecodeError:
                            # 尝试处理非标准JSON响应
                            text = response.text.strip()
                            if text.startswith('(') and text.endswith(')'):
                                text = text[1:-1]  # 移除JSONP包装
                                return json.loads(text)
                            logger.warning(f"JSON解析失败，尝试次数: {attempt + 1}")
                    else:
                        logger.warning(f"响应内容为空，尝试次数: {attempt + 1}")
                else:
                    logger.warning(f"HTTP状态码: {response.status_code}，尝试次数: {attempt + 1}")
                
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    
            except Exception as e:
                logger.warning(f"请求异常: {e}，尝试次数: {attempt + 1}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
        
        return None
    
    def get_stock_basic_info(self, stock_code: str) -> Dict:
        """获取股票基本信息（使用最可靠的API）"""
        logger.info(f"📊 获取股票 {stock_code} 基本信息")
        
        # 使用push2_stock_info API
        url = 'http://push2.eastmoney.com/api/qt/stock/get'
        params = {
            'secid': f'0.{stock_code}',
            'fields': 'f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f116,f117,f162,f163,f164,f168,f169,f170,f184,f185'
        }
        
        data = self._make_request(url, params)
        
        result = {
            'stock_code': stock_code,
            'stock_name': '',
            'current_price': 0.0,
            'market_cap': 0.0,
            'pe_ratio': 0.0,
            'pb_ratio': 0.0,
            'data_source': 'push2_stock_info',
            'success': False
        }
        
        if data and data.get('data'):
            stock_data = data['data']
            result.update({
                'stock_name': stock_data.get('f58', ''),
                'current_price': stock_data.get('f43', 0) / 100.0,  # 价格需要除以100
                'market_cap': stock_data.get('f116', 0),
                'pe_ratio': stock_data.get('f162', 0),
                'pb_ratio': stock_data.get('f163', 0),
                'success': True
            })
            logger.info(f"✅ 基本信息获取成功: {result['stock_name']}")
        else:
            logger.warning(f"❌ 基本信息获取失败")
        
        return result
    
    def get_shareholder_info_web(self, stock_code: str) -> Dict:
        """通过网页抓取获取股东信息"""
        logger.info(f"🕷️ 网页抓取股票 {stock_code} 股东信息")
        
        result = {
            'stock_code': stock_code,
            'first_shareholder_name': '',
            'first_shareholder_ratio': 0.0,
            'top_shareholders': [],
            'data_source': 'web_scraping',
            'success': False
        }
        
        try:
            # 尝试多个网页源
            urls_to_try = [
                f'http://f10.eastmoney.com/ShareholderResearch/ShareholderResearchAjax?code={stock_code}',
                f'http://basic.10jqka.com.cn/{stock_code}/holder.html',
                f'http://stockpage.10jqka.com.cn/{stock_code}/holder/'
            ]
            
            for url in urls_to_try:
                try:
                    response = self.session.get(url, timeout=15)
                    if response.status_code == 200 and response.text:
                        # 解析股东信息
                        shareholders = self._parse_shareholder_html(response.text)
                        if shareholders:
                            result['top_shareholders'] = shareholders
                            if shareholders:
                                result['first_shareholder_name'] = shareholders[0].get('name', '')
                                result['first_shareholder_ratio'] = shareholders[0].get('ratio', 0.0)
                            result['success'] = True
                            logger.info(f"✅ 网页抓取成功: {result['first_shareholder_name']}")
                            break
                except Exception as e:
                    logger.debug(f"尝试URL失败 {url}: {e}")
                    continue
            
            if not result['success']:
                logger.warning(f"❌ 所有网页源都失败")
        
        except Exception as e:
            logger.error(f"❌ 网页抓取异常: {e}")
        
        return result
    
    def _parse_shareholder_html(self, html_content: str) -> List[Dict]:
        """解析HTML中的股东信息"""
        shareholders = []
        
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 查找股东表格
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for i, row in enumerate(rows[1:], 1):  # 跳过表头
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 3:
                        name = cells[1].get_text(strip=True) if len(cells) > 1 else ''
                        ratio_text = cells[2].get_text(strip=True) if len(cells) > 2 else '0'
                        
                        # 解析持股比例
                        ratio = self._parse_ratio(ratio_text)
                        
                        if name and ratio > 0:
                            shareholders.append({
                                'rank': i,
                                'name': name,
                                'ratio': ratio
                            })
                    
                    if len(shareholders) >= 10:  # 只取前10大股东
                        break
                
                if shareholders:  # 找到数据就退出
                    break
        
        except ImportError:
            logger.warning("BeautifulSoup未安装，跳过HTML解析")
        except Exception as e:
            logger.debug(f"HTML解析失败: {e}")
        
        return shareholders
    
    def _parse_ratio(self, ratio_text: str) -> float:
        """解析持股比例文本"""
        try:
            # 移除%符号和其他非数字字符
            clean_text = re.sub(r'[^\d.]', '', ratio_text)
            if clean_text:
                ratio = float(clean_text)
                # 如果数值大于1，可能是百分比形式
                if ratio > 1:
                    ratio = ratio / 100
                return ratio
        except:
            pass
        return 0.0
    
    def get_shareholder_info_alternative(self, stock_code: str) -> Dict:
        """使用替代方法获取股东信息"""
        logger.info(f"🔄 使用替代方法获取股票 {stock_code} 股东信息")
        
        result = {
            'stock_code': stock_code,
            'first_shareholder_name': '',
            'first_shareholder_ratio': 0.0,
            'estimated_controller': '',
            'controller_type': 'unknown',
            'data_source': 'alternative_method',
            'success': False
        }
        
        # 基于股票代码和名称的启发式分析
        basic_info = self.get_stock_basic_info(stock_code)
        if basic_info.get('success'):
            stock_name = basic_info.get('stock_name', '')
            
            # 分析公司名称特征
            controller_analysis = self._analyze_company_name(stock_name)
            result.update(controller_analysis)
            result['success'] = True
            
            logger.info(f"✅ 替代方法分析完成: {result['controller_type']}")
        
        return result
    
    def _analyze_company_name(self, company_name: str) -> Dict:
        """基于公司名称分析控制人性质"""
        result = {
            'estimated_controller': '',
            'controller_type': 'unknown',
            'confidence': 0.0,
            'analysis_factors': []
        }
        
        if not company_name:
            return result
        
        # 国有企业关键词
        state_keywords = [
            '中国', '国家', '中央', '国资', '国有', '央企',
            '中信', '华润', '招商局', '中粮', '保利', '中建',
            '中铁', '中交', '国电', '华能', '中石油', '中石化',
            '工商银行', '建设银行', '中国银行', '农业银行'
        ]
        
        # 民营企业关键词
        private_keywords = [
            '平安', '腾讯', '阿里', '百度', '京东', '美团',
            '恒大', '万达', '复星', '泛海', '华为', '小米'
        ]
        
        # 地方国企关键词
        local_state_keywords = [
            '市政', '城投', '地铁', '水务', '燃气', '公交',
            '发展', '建设', '投资', '控股', '集团'
        ]
        
        # 分析名称
        state_score = 0
        private_score = 0
        
        for keyword in state_keywords:
            if keyword in company_name:
                state_score += 3
                result['analysis_factors'].append(f'国有关键词: {keyword}')
        
        for keyword in private_keywords:
            if keyword in company_name:
                private_score += 3
                result['analysis_factors'].append(f'民营关键词: {keyword}')
        
        for keyword in local_state_keywords:
            if keyword in company_name:
                state_score += 1
                result['analysis_factors'].append(f'地方国企关键词: {keyword}')
        
        # 特殊规则
        if company_name.startswith('中国') or company_name.startswith('国家'):
            state_score += 5
            result['analysis_factors'].append('以"中国"或"国家"开头')
        
        if '银行' in company_name:
            if any(keyword in company_name for keyword in ['平安', '民生', '浦发']):
                private_score += 2
            else:
                state_score += 2
        
        # 确定类型
        if state_score > private_score and state_score >= 2:
            result['controller_type'] = 'state'
            result['confidence'] = min(state_score / 10.0, 1.0)
            result['estimated_controller'] = '国有控制'
        elif private_score > state_score and private_score >= 2:
            result['controller_type'] = 'private'
            result['confidence'] = min(private_score / 10.0, 1.0)
            result['estimated_controller'] = '民营控制'
        else:
            result['controller_type'] = 'unknown'
            result['confidence'] = 0.3
            result['estimated_controller'] = '无法确定'
        
        return result
    
    def get_comprehensive_info(self, stock_code: str) -> Dict:
        """获取综合信息"""
        logger.info(f"🎯 获取股票 {stock_code} 综合信息")
        
        result = {
            'stock_code': stock_code,
            'collection_time': datetime.now().isoformat(),
            'data_sources_used': [],
            'overall_success': False
        }
        
        # 1. 获取基本信息
        basic_info = self.get_stock_basic_info(stock_code)
        result.update(basic_info)
        if basic_info.get('success'):
            result['data_sources_used'].append('basic_info')
        
        # 2. 尝试获取股东信息
        shareholder_info = self.get_shareholder_info_web(stock_code)
        if shareholder_info.get('success'):
            result.update(shareholder_info)
            result['data_sources_used'].append('web_scraping')
        else:
            # 使用替代方法
            alternative_info = self.get_shareholder_info_alternative(stock_code)
            if alternative_info.get('success'):
                result.update(alternative_info)
                result['data_sources_used'].append('alternative_analysis')
        
        # 3. 评估整体成功率
        result['overall_success'] = len(result['data_sources_used']) > 0
        
        # 4. 生成最终的SOE分类
        soe_classification = self._classify_soe_property(result)
        result.update(soe_classification)
        
        logger.info(f"✅ 综合信息收集完成: {result.get('stock_name', stock_code)} "
                   f"- SOE类型: {result.get('soe_property', 'unknown')}")
        
        return result
    
    def _classify_soe_property(self, data: Dict) -> Dict:
        """基于收集的数据分类SOE属性"""
        classification = {
            'soe_property': 'unknown',
            'confidence_score': 0.0,
            'classification_method': 'unknown',
            'evidence': []
        }
        
        # 优先使用股东信息
        if data.get('first_shareholder_name'):
            shareholder_name = data['first_shareholder_name']
            
            # 国有股东关键词
            state_shareholder_keywords = [
                '国资委', '财政厅', '财政局', '中央汇金', '社保基金',
                '国开金融', '中投', '汇金', '国有', '中央', '国家'
            ]
            
            # 民营股东关键词
            private_shareholder_keywords = [
                '平安', '腾讯', '阿里', '恒大', '万达', '复星'
            ]
            
            for keyword in state_shareholder_keywords:
                if keyword in shareholder_name:
                    classification['soe_property'] = 'state_owned'
                    classification['confidence_score'] = 0.9
                    classification['classification_method'] = 'shareholder_analysis'
                    classification['evidence'].append(f'第一大股东含国有关键词: {keyword}')
                    return classification
            
            for keyword in private_shareholder_keywords:
                if keyword in shareholder_name:
                    classification['soe_property'] = 'private'
                    classification['confidence_score'] = 0.9
                    classification['classification_method'] = 'shareholder_analysis'
                    classification['evidence'].append(f'第一大股东含民营关键词: {keyword}')
                    return classification
        
        # 使用控制人类型
        controller_type = data.get('controller_type', 'unknown')
        if controller_type != 'unknown':
            if controller_type == 'state':
                classification['soe_property'] = 'state_owned'
            elif controller_type == 'private':
                classification['soe_property'] = 'private'
            
            classification['confidence_score'] = data.get('confidence', 0.5)
            classification['classification_method'] = 'name_analysis'
            classification['evidence'] = data.get('analysis_factors', [])
            return classification
        
        # 默认低置信度分类
        classification['confidence_score'] = 0.1
        classification['classification_method'] = 'default'
        
        return classification
    
    def batch_collect(self, stock_codes: List[str], save_file: str = None) -> List[Dict]:
        """批量收集股票信息"""
        logger.info(f"🚀 开始批量收集 {len(stock_codes)} 只股票信息")
        
        results = []
        
        for i, stock_code in enumerate(stock_codes, 1):
            logger.info(f"📊 处理进度: {i}/{len(stock_codes)} - {stock_code}")
            
            try:
                info = self.get_comprehensive_info(stock_code)
                results.append(info)
                
                # 进度报告
                if i % 5 == 0:
                    success_count = sum(1 for r in results if r.get('overall_success'))
                    logger.info(f"✅ 已完成 {i} 只股票，成功率: {success_count/i*100:.1f}%")
                
            except Exception as e:
                logger.error(f"❌ 处理股票 {stock_code} 时出错: {e}")
                results.append({
                    'stock_code': stock_code,
                    'error': str(e),
                    'overall_success': False,
                    'collection_time': datetime.now().isoformat()
                })
        
        # 保存结果
        if save_file:
            df = pd.DataFrame(results)
            df.to_csv(save_file, index=False, encoding='utf-8-sig')
            logger.info(f"💾 结果已保存到: {save_file}")
        
        # 统计分析
        success_count = sum(1 for r in results if r.get('overall_success'))
        soe_count = sum(1 for r in results if r.get('soe_property') == 'state_owned')
        private_count = sum(1 for r in results if r.get('soe_property') == 'private')
        
        logger.info("=" * 60)
        logger.info("📊 批量收集结果统计:")
        logger.info(f"   总处理数: {len(results)}")
        logger.info(f"   成功收集: {success_count} ({success_count/len(results)*100:.1f}%)")
        logger.info(f"   国有企业: {soe_count} ({soe_count/len(results)*100:.1f}%)")
        logger.info(f"   民营企业: {private_count} ({private_count/len(results)*100:.1f}%)")
        logger.info("=" * 60)
        
        return results

def test_optimized_collector():
    """测试优化收集器"""
    collector = OptimizedEastmoneyCollector()
    
    # 测试股票列表
    test_stocks = [
        '000001',  # 平安银行
        '000002',  # 万科A
        '000858',  # 五粮液
        '600036',  # 招商银行
        '600000',  # 浦发银行
        '601398',  # 工商银行
        '601939',  # 建设银行
        '601988',  # 中国银行
        '600519',  # 贵州茅台
        '000858'   # 五粮液
    ]
    
    logger.info("🚀 开始测试优化的东方财富收集器")
    
    results = collector.batch_collect(
        test_stocks, 
        'optimized_eastmoney_results.csv'
    )
    
    return results

if __name__ == "__main__":
    test_optimized_collector()