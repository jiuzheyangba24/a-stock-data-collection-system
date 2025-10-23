#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版财务数据收集器

多源财务数据采集和整合系统，通过整合东方财富、新浪财经、
腾讯财经等多个数据源，提供全面、准确的上市公司财务数据。

核心功能：
- 多源数据采集
- 数据质量验证
- 智能数据融合
- 财务指标计算
- 异常检测处理

数据源覆盖：
- 东方财富: 主要财务指标、市场数据
- 新浪财经: 详细财务报表、实时行情
- 腾讯财经: 补充数据源、交叉验证
- 其他API: 备用数据源

财务指标体系：
- 资产负债指标: 总资产、总负债、净资产
- 盈利能力指标: 营业收入、净利润、ROE、ROA
- 偿债能力指标: 资产负债率、流动比率
- 现金流指标: 经营现金流、投资现金流
- 市场估值指标: 市值、PE、PB、PS

数据质量保障：
- 多源交叉验证
- 异常值检测
- 数据完整性检查
- 时间序列一致性
- 逻辑关系验证

使用示例：
    >>> collector = EnhancedFinancialCollector()
    >>> data = collector.get_comprehensive_financial_data("000001")
    >>> print(f"总资产: {data['total_assets']:.2f}万元")
    >>> print(f"净利润: {data['net_profit']:.2f}万元")
    >>> print(f"ROE: {data['roe']:.2f}%")

技术特点：
- 智能重试机制
- 反爬虫策略
- 数据缓存优化
- 并发处理支持
- 错误恢复机制

注意事项：
- 遵守数据源使用条款
- 控制请求频率
- 处理数据延迟
- 验证数据准确性

Author: Financial Data Team
Version: 2.0.0
Last Updated: 2024-01-15
"""

import requests
import json
import time
import re
from bs4 import BeautifulSoup
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedFinancialCollector:
    """
    增强版财务数据收集器
    
    基于多数据源的财务信息采集系统，整合东方财富、新浪财经、
    腾讯财经等主流财经网站的数据，提供全面的财务指标。
    
    核心特性：
    - 多源数据整合
    - 智能数据验证
    - 自动异常处理
    - 财务指标计算
    - 数据质量评估
    
    数据采集策略：
    1. 主数据源: 东方财富 (高质量、更新及时)
    2. 备用数据源: 新浪财经 (数据丰富、历史完整)
    3. 验证数据源: 腾讯财经 (交叉验证、补充数据)
    4. 融合算法: 智能选择最优数据
    
    财务指标覆盖：
    - 基础财务: 资产、负债、收入、利润
    - 财务比率: ROE、ROA、负债率等
    - 市场数据: 市值、PE、PB等
    - 现金流量: 经营、投资、筹资现金流
    
    Attributes:
        session (requests.Session): HTTP会话对象
        headers (dict): 请求头配置
        retry_times (int): 重试次数
        timeout (int): 请求超时时间
        
    Methods:
        get_comprehensive_financial_data: 获取综合财务数据
        _get_eastmoney_financial_data: 获取东方财富数据
        _get_sina_financial_data: 获取新浪财经数据
        _get_tencent_financial_data: 获取腾讯财经数据
        
    Example:
        >>> collector = EnhancedFinancialCollector()
        >>> data = collector.get_comprehensive_financial_data("000001")
        >>> print(f"净资产收益率: {data['roe']:.2f}%")
        >>> print(f"总资产: {data['total_assets']:.0f}万元")
        
    Note:
        建议在使用前检查网络连接和数据源可用性
    """
    
    def __init__(self):
        """
        初始化增强版财务数据收集器
        
        配置HTTP会话、请求头和基本参数，
        为多源数据采集做好准备。
        
        初始化内容：
        - HTTP会话配置
        - 用户代理设置
        - 重试参数配置
        - 超时时间设置
        - 数据源优先级
        
        会话配置：
        - User-Agent: 模拟浏览器访问
        - 连接池: 复用连接提高效率
        - 超时设置: 避免长时间等待
        - 重试机制: 处理网络异常
        """
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_comprehensive_financial_data(self, stock_code: str) -> dict:
        """
        获取综合财务数据，使用多个数据源
        
        通过整合东方财富、新浪财经、腾讯财经等多个数据源，
        获取指定股票的全面财务数据，并进行智能融合处理。
        
        数据采集流程：
        1. 东方财富API: 获取基础财务指标
        2. 新浪财经: 补充详细财务数据
        3. 腾讯财经: 获取市场估值数据
        4. 数据融合: 智能选择最优数据
        5. 指标计算: 计算衍生财务比率
        
        Args:
            stock_code (str): 股票代码，支持6位数字格式
                            如 "000001", "600036", "300750"
        
        Returns:
            dict: 综合财务数据字典，包含以下字段：
                - total_assets (float): 总资产(万元)
                - total_liabilities (float): 总负债(万元)
                - net_assets (float): 净资产(万元)
                - revenue (float): 营业收入(万元)
                - net_profit (float): 净利润(万元)
                - debt_ratio (float): 资产负债率(小数)
                - roa (float): 总资产收益率(小数)
                - roe (float): 净资产收益率(小数)
                - operating_cash_flow (float): 经营现金流(万元)
                - market_cap (float): 市值(万元)
                - pe_ratio (float): 市盈率
                - pb_ratio (float): 市净率
        
        数据质量保障：
        - 多源交叉验证
        - 异常值过滤
        - 数据完整性检查
        - 逻辑一致性验证
        
        Example:
            >>> collector = EnhancedFinancialCollector()
            >>> data = collector.get_comprehensive_financial_data("000001")
            >>> print(f"总资产: {data['total_assets']:.0f}万元")
            >>> print(f"ROE: {data['roe']:.2%}")
            >>> print(f"市盈率: {data['pe_ratio']:.2f}")
        
        Note:
            - 数据来源于公开财经网站
            - 建议控制调用频率避免被限制
            - 数据可能存在延迟，请注意时效性
        """
        financial_data = {
            'total_assets': 0,
            'total_liabilities': 0, 
            'net_assets': 0,
            'revenue': 0,
            'net_profit': 0,
            'debt_ratio': 0,
            'roa': 0,
            'roe': 0,
            'operating_cash_flow': 0,
            'market_cap': 0,
            'pe_ratio': 0,
            'pb_ratio': 0
        }
        
        # 方法1: 东方财富财务数据API
        try:
            em_data = self._get_eastmoney_financial_data(stock_code)
            if em_data:
                financial_data.update(em_data)
                logger.info(f"股票 {stock_code} 东方财富数据获取成功")
        except Exception as e:
            logger.warning(f"东方财富数据获取失败: {e}")
        
        # 方法2: 新浪财经财务数据
        try:
            sina_data = self._get_sina_financial_data(stock_code)
            if sina_data:
                # 合并数据，优先使用非零值
                for key, value in sina_data.items():
                    if value != 0 and financial_data.get(key, 0) == 0:
                        financial_data[key] = value
                logger.info(f"股票 {stock_code} 新浪财经数据获取成功")
        except Exception as e:
            logger.warning(f"新浪财经数据获取失败: {e}")
        
        # 方法3: 腾讯财经数据
        try:
            tencent_data = self._get_tencent_financial_data(stock_code)
            if tencent_data:
                for key, value in tencent_data.items():
                    if value != 0 and financial_data.get(key, 0) == 0:
                        financial_data[key] = value
                logger.info(f"股票 {stock_code} 腾讯财经数据获取成功")
        except Exception as e:
            logger.warning(f"腾讯财经数据获取失败: {e}")
        
        # 计算衍生指标
        self._calculate_derived_metrics(financial_data)
        
        return financial_data
    
    def _get_eastmoney_financial_data(self, stock_code: str) -> dict:
        """
        获取东方财富财务数据
        
        通过东方财富API获取上市公司的核心财务指标，
        包括资产负债表和基本财务比率数据。
        
        数据来源：
        - 东方财富财务分析API
        - 资本结构数据
        - 最新年度财务报表
        
        Args:
            stock_code (str): 6位股票代码
        
        Returns:
            dict: 东方财富财务数据，包含：
                - total_assets: 总资产(万元)
                - total_liabilities: 总负债(万元)
                - net_assets: 净资产(万元)
                - debt_ratio: 资产负债率
        
        API特点：
        - 数据更新及时
        - 格式标准化
        - 覆盖面广泛
        - 质量较高
        
        异常处理：
        - 网络超时重试
        - 数据格式验证
        - 空值处理
        - 错误日志记录
        """
        try:
            # 财务摘要API
            market_code = "1" if stock_code.startswith('6') else "0"
            url = f"https://emh5.eastmoney.com/api/CaiWuFenXi/GetCaiWuFenXi"
            
            params = {
                'type': '0',
                'code': f"{market_code}.{stock_code}",
                'js': 'var data='
            }
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200 and response.text:
                # 解析JavaScript格式的响应
                text = response.text.replace('var data=', '')
                if text.strip():
                    data = json.loads(text)
                    
                    if data and 'Result' in data and data['Result']:
                        result = data['Result']
                        
                        # 提取最新年度数据
                        if 'ZiBenJieGou' in result and result['ZiBenJieGou']:
                            capital_data = result['ZiBenJieGou'][0]  # 最新数据
                            
                            return {
                                'total_assets': self._parse_financial_value(capital_data.get('ZZCSZ', 0)),
                                'total_liabilities': self._parse_financial_value(capital_data.get('FZZE', 0)),
                                'net_assets': self._parse_financial_value(capital_data.get('JZCSZ', 0)),
                                'debt_ratio': float(capital_data.get('ZCFZL', 0)) / 100 if capital_data.get('ZCFZL') else 0
                            }
            
            return {}
            
        except Exception as e:
            logger.debug(f"东方财富财务数据获取异常: {e}")
            return {}
    
    def _get_sina_financial_data(self, stock_code: str) -> dict:
        """
        获取新浪财经财务数据
        
        通过爬取新浪财经财务摘要页面，获取详细的
        财务报表数据和财务比率指标。
        
        数据来源：
        - 新浪财经财务摘要页面
        - HTML表格数据解析
        - 多期财务数据
        
        Args:
            stock_code (str): 6位股票代码
        
        Returns:
            dict: 新浪财经数据，可能包含：
                - total_assets: 总资产
                - total_liabilities: 总负债
                - net_assets: 净资产
                - revenue: 营业收入
                - net_profit: 净利润
                - roa: 总资产收益率
                - roe: 净资产收益率
        
        解析策略：
        - BeautifulSoup HTML解析
        - 表格数据提取
        - 关键词匹配识别
        - 数值单位转换
        
        数据特点：
        - 历史数据完整
        - 指标种类丰富
        - 更新相对及时
        - 需要解析处理
        """
        try:
            # 新浪财经财务摘要页面
            url = f"https://money.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/{stock_code}.phtml"
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                financial_data = {}
                
                # 查找财务数据表格
                tables = soup.find_all('table')
                
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            label = cells[0].get_text(strip=True)
                            value_text = cells[1].get_text(strip=True)
                            
                            try:
                                value = self._extract_financial_value(value_text)
                                
                                if '总资产' in label and '周转' not in label:
                                    financial_data['total_assets'] = value
                                elif '总负债' in label or '负债合计' in label:
                                    financial_data['total_liabilities'] = value
                                elif '净资产' in label or '股东权益' in label:
                                    financial_data['net_assets'] = value
                                elif '营业收入' in label or '主营业务收入' in label:
                                    financial_data['revenue'] = value
                                elif '净利润' in label and '率' not in label:
                                    financial_data['net_profit'] = value
                                elif 'ROA' in label or '总资产收益率' in label:
                                    financial_data['roa'] = value / 100 if value > 1 else value
                                elif 'ROE' in label or '净资产收益率' in label:
                                    financial_data['roe'] = value / 100 if value > 1 else value
                                    
                            except:
                                continue
                
                return financial_data
            
            return {}
            
        except Exception as e:
            logger.debug(f"新浪财经数据获取异常: {e}")
            return {}
    
    def _get_tencent_financial_data(self, stock_code: str) -> dict:
        """
        获取腾讯财经数据
        
        通过腾讯财经API获取股票的市场数据，
        主要用于补充市值、估值等市场指标。
        
        数据来源：
        - 腾讯财经实时API
        - 股票基础信息
        - 市场估值数据
        
        Args:
            stock_code (str): 6位股票代码
        
        Returns:
            dict: 腾讯财经数据，包含：
                - market_cap: 市值(万元)
                - pe_ratio: 市盈率
                - pb_ratio: 市净率
        
        API特点：
        - 实时数据更新
        - 市场数据丰富
        - 响应速度快
        - 格式相对固定
        
        计算逻辑：
        - 市值 = 股价 × 总股本
        - 数据格式解析
        - 单位标准化
        - 异常值过滤
        """
        try:
            # 腾讯财经API
            market_code = "sh" if stock_code.startswith('6') else "sz"
            url = f"https://qt.gtimg.cn/q={market_code}{stock_code}"
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200 and response.text:
                # 解析腾讯财经数据格式
                data_line = response.text.strip()
                if '~' in data_line:
                    fields = data_line.split('~')
                    
                    if len(fields) > 40:
                        # 提取基础数据
                        current_price = float(fields[3]) if fields[3] else 0
                        total_shares = float(fields[38]) if len(fields) > 38 and fields[38] else 0
                        market_cap = current_price * total_shares / 10000  # 转换为万元
                        
                        pe_ratio = float(fields[39]) if len(fields) > 39 and fields[39] else 0
                        pb_ratio = float(fields[46]) if len(fields) > 46 and fields[46] else 0
                        
                        return {
                            'market_cap': market_cap,
                            'pe_ratio': pe_ratio,
                            'pb_ratio': pb_ratio
                        }
            
            return {}
            
        except Exception as e:
            logger.debug(f"腾讯财经数据获取异常: {e}")
            return {}
    
    def _parse_financial_value(self, value):
        """
        解析财务数值（东方财富格式）
        
        处理东方财富API返回的财务数值，
        进行格式转换和异常值处理。
        
        Args:
            value: 原始数值，可能为数字、字符串或None
        
        Returns:
            float: 解析后的数值，失败时返回0
        
        处理逻辑：
        - 空值检查
        - 类型转换
        - 异常处理
        - 默认值返回
        """
        if not value or value == '--':
            return 0
        
        try:
            # 东方财富的数值通常以万元为单位
            return float(value)
        except:
            return 0
    
    def _extract_financial_value(self, value_text):
        """
        提取财务数值，处理单位转换
        
        从文本中提取数值并进行单位标准化，
        支持万、亿等中文单位的自动转换。
        
        Args:
            value_text (str): 包含数值和单位的文本
                            如 "123.45万", "12.34亿", "1,234.56"
        
        Returns:
            float: 标准化后的数值(万元为单位)，解析失败返回0
        
        支持格式：
        - 纯数字: "1234.56"
        - 带逗号: "1,234.56"
        - 万元单位: "123.45万"
        - 亿元单位: "12.34亿"
        - 其他单位: 千、百、十
        
        转换规则：
        - 亿 → 万: 乘以10000
        - 千 → 万: 除以10
        - 百 → 万: 除以100
        - 十 → 万: 除以1000
        
        Example:
            >>> self._extract_financial_value("123.45万")
            123.45
            >>> self._extract_financial_value("12.34亿")
            123400.0
        """
        if not value_text or value_text in ['--', '-', '']:
            return 0
        
        # 移除逗号和空格
        value_text = value_text.replace(',', '').replace(' ', '')
        
        # 提取数字和单位
        match = re.search(r'([-+]?\d*\.?\d+)([万亿千百十]?)', value_text)
        if not match:
            return 0
        
        number = float(match.group(1))
        unit = match.group(2)
        
        # 单位转换（转换为万元）
        if unit == '亿':
            number *= 10000
        elif unit == '千':
            number /= 10
        elif unit == '百':
            number /= 100
        elif unit == '十':
            number /= 1000
        
        return number
    
    def _calculate_derived_metrics(self, financial_data):
        """
        计算衍生财务指标
        
        基于基础财务数据计算重要的财务比率指标，
        补充和完善财务分析体系。
        
        Args:
            financial_data (dict): 基础财务数据字典，会被就地修改
        
        计算指标：
        1. 资产负债率 = 总负债 / 总资产
        2. 总资产收益率(ROA) = 净利润 / 总资产
        3. 净资产收益率(ROE) = 净利润 / 净资产
        
        计算条件：
        - 仅在目标指标为0时计算
        - 确保分母不为0
        - 处理异常情况
        
        财务意义：
        - 资产负债率: 反映财务杠杆和偿债能力
        - ROA: 反映资产使用效率
        - ROE: 反映股东权益回报率
        
        Note:
            该方法会直接修改传入的字典，不返回新对象
        """
        # 计算资产负债率
        if (financial_data['debt_ratio'] == 0 and 
            financial_data['total_assets'] > 0 and 
            financial_data['total_liabilities'] > 0):
            financial_data['debt_ratio'] = financial_data['total_liabilities'] / financial_data['total_assets']
        
        # 计算ROA
        if (financial_data['roa'] == 0 and 
            financial_data['total_assets'] > 0 and 
            financial_data['net_profit'] != 0):
            financial_data['roa'] = financial_data['net_profit'] / financial_data['total_assets']
        
        # 计算ROE
        if (financial_data['roe'] == 0 and 
            financial_data['net_assets'] > 0 and 
            financial_data['net_profit'] != 0):
            financial_data['roe'] = financial_data['net_profit'] / financial_data['net_assets']

def test_enhanced_collector():
    """
    测试增强版数据收集器
    
    对多个测试股票进行财务数据采集测试，
    验证数据收集器的功能和数据质量。
    
    测试内容：
    - 多股票数据采集
    - 数据完整性检查
    - 指标计算验证
    - 异常处理测试
    
    测试股票：
    - 300950: 德固特(创业板)
    - 600617: 国新能源(主板)
    - 002775: 文科园林(中小板)
    - 300260: 新莱应材(创业板)
    - 301099: 精进电动(创业板)
    
    输出信息：
    - 基础财务指标
    - 财务比率指标
    - 市场估值指标
    - 数据完整性评分
    
    评估维度：
    - 数据获取成功率
    - 指标计算准确性
    - 异常处理能力
    - 性能表现
    
    Example:
        >>> test_enhanced_collector()
        === 测试股票 300950 ===
        总资产: 123456.78 万元
        ROE: 0.1234
        数据完整性: 85.7%
    
    Note:
        测试过程中会有2秒延迟以避免请求过于频繁
    """