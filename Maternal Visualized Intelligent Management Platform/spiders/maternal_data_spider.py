import json
import time
import os
import logging
from datetime import datetime
from bs4 import BeautifulSoup
from .request_manager import RequestManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("spiders/maternal_data_spider.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("MaternalDataSpider")

class MaternalDataSpider:
    """孕产妇健康数据爬虫，从公共卫生网站爬取相关信息"""
    
    def __init__(self):
        self.request_manager = RequestManager()
        self.data_storage = []
        self.output_dir = "data/crawled"
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
        
    def fetch_who_maternal_data(self):
        """从WHO网站爬取孕产妇健康数据，持续尝试直到成功获取数据"""
        max_retries = 10
        retry_count = 0
        
        # 尝试多个WHO相关URL
        urls = [
            "https://www.who.int/health-topics/maternal-health",
            "https://www.who.int/teams/maternal-newborn-child-adolescent-and-ageing-health",
            "https://www.who.int/news-room/fact-sheets/detail/maternal-mortality"
        ]
        
        while retry_count < max_retries:
            for url in urls:
                try:
                    logger.info(f"WHO数据爬取尝试 {retry_count + 1}/{max_retries}, 正在访问: {url}")
                    response = self.request_manager.get_with_retry(url, timeout=15, max_retries=3)
                    
                    if response and response.status_code == 200:
                        soup = BeautifulSoup(response.text, 'html.parser')
                        data = []
                        
                        # 尝试多种数据提取方法
                        # 1. 查找所有可能的内容块
                        content_containers = soup.find_all(['div', 'section'], class_=['content', 'body', 'main-content', 'sf-content-block'])
                        
                        # 2. 查找所有标题和对应内容
                        all_h_tags = soup.find_all(['h2', 'h3', 'h4'])
                        
                        # 从内容容器提取
                        for container in content_containers:
                            title_elements = container.find_all(['h2', 'h3', 'h4'])
                            for title_elem in title_elements:
                                title = title_elem.text.strip()
                                # 检查是否与孕产妇健康相关
                                if any(keyword in title.lower() for keyword in ['maternal', 'pregnancy', 'mother', 'birth', 'antenatal', 'postnatal']):
                                    # 获取内容段落
                                    content = ''
                                    next_p = title_elem.find_next_sibling('p')
                                    if next_p:
                                        content = next_p.text.strip()
                                        # 获取更多后续段落
                                        next_siblings = next_p.find_next_siblings(['p', 'ul', 'ol'])
                                        for sibling in next_siblings[:3]:  # 最多获取3个后续元素
                                            if sibling.name == 'p':
                                                content += '\n' + sibling.text.strip()
                                            elif sibling.name in ['ul', 'ol']:
                                                list_items = sibling.find_all('li')
                                                for item in list_items[:5]:  # 最多获取5个列表项
                                                    content += '\n- ' + item.text.strip()
                                
                                if title and (content or any(keyword in title.lower() for keyword in ['maternal', 'pregnancy', 'mother'])):
                                    data.append({
                                        'source': 'WHO',
                                        'title': title,
                                        'content': content,
                                        'url': url,
                                        'category': 'content',
                                        'crawled_at': datetime.now().isoformat()
                                    })
                        
                        # 从所有标题提取
                        for h_tag in all_h_tags:
                            title = h_tag.text.strip()
                            if len(title) > 10 and any(keyword in title.lower() for keyword in ['maternal', 'pregnancy', 'mother', 'birth']):
                                # 避免重复
                                if not any(item['title'] == title for item in data):
                                    # 获取相关内容
                                    content = ''
                                    next_p = h_tag.find_next_sibling('p')
                                    if next_p:
                                        content = next_p.text.strip()[:300] + '...' if len(next_p.text) > 300 else next_p.text.strip()
                                
                                    data.append({
                                        'source': 'WHO',
                                        'title': title,
                                        'content': content,
                                        'url': url,
                                        'category': 'content',
                                        'crawled_at': datetime.now().isoformat()
                                    })
                        
                        # 去重
                        unique_data = []
                        seen_titles = set()
                        for item in data:
                            if item['title'] not in seen_titles and len(item['title']) > 5:
                                seen_titles.add(item['title'])
                                unique_data.append(item)
                        
                        if unique_data:
                            logger.info(f"WHO数据爬取成功！获取了{len(unique_data)}条记录")
                            return unique_data
                
                except Exception as e:
                    logger.error(f"WHO爬取异常: {str(e)}")
            
            retry_count += 1
            wait_time = min(5 * retry_count, 30)  # 指数退避，最大30秒
            logger.info(f"WHO爬取失败，{wait_time}秒后重试...")
            time.sleep(wait_time)
        
        logger.warning("WHO数据爬取最终失败，尝试其他数据来源")
        return []
    
    def fetch_cdc_maternal_data(self):
        """从CDC网站爬取孕产妇和婴儿健康数据，持续尝试直到成功获取数据"""
        max_retries = 10
        retry_count = 0
        
        # 尝试多个CDC相关URL
        urls = [
            "https://www.cdc.gov/reproductivehealth/maternal-health/index.html",
            "https://www.cdc.gov/reproductivehealth/maternalinfanthealth/index.htm",
            "https://www.cdc.gov/maternalinfanthealth/pregnancy-complications.html",
            "https://www.cdc.gov/women/life-stages/childbearing.html"
        ]
        
        while retry_count < max_retries:
            for url in urls:
                try:
                    logger.info(f"CDC数据爬取尝试 {retry_count + 1}/{max_retries}, 正在访问: {url}")
                    response = self.request_manager.get_with_retry(url, timeout=15, max_retries=3)
                    
                    if response and response.status_code == 200:
                        soup = BeautifulSoup(response.text, 'html.parser')
                        data = []
                        
                        # 尝试多种数据提取方法
                        # 1. 查找卡片式内容
                        cards = soup.find_all(['div', 'article'], class_=['card', 'card-content', 'card-item', 'feature-card'])
                        
                        # 2. 查找主要内容区域
                        main_content = soup.find('main') or soup.find('div', class_='main-content') or soup.find('div', class_='content')
                        
                        # 从卡片提取数据
                        for card in cards:
                            # 获取标题
                            title_elem = card.find(['h2', 'h3', 'h4'])
                            if not title_elem:
                                continue
                            
                            title = title_elem.text.strip()
                            # 检查是否与孕产妇健康相关
                            if any(keyword in title.lower() for keyword in ['maternal', 'pregnancy', 'mother', 'birth', 'antenatal', 'postpartum']):
                                # 获取链接
                                link_elem = card.find('a', href=True) or title_elem.find_parent('a')
                                link = link_elem['href'] if link_elem else url
                                if link.startswith('/'):
                                    link = f"https://www.cdc.gov{link}"
                                
                                # 获取内容
                                content = ''
                                paragraphs = card.find_all('p')
                                if paragraphs:
                                    content = '\n'.join([p.text.strip() for p in paragraphs])
                                else:
                                    # 尝试查找标题后的段落
                                    next_p = title_elem.find_next_sibling('p')
                                    if next_p:
                                        content = next_p.text.strip()
                                
                                data.append({
                                    'source': 'CDC',
                                    'title': title,
                                    'content': content,
                                    'url': link,
                                    'category': 'resource',
                                    'crawled_at': datetime.now().isoformat()
                                })
                        
                        # 从主内容区域提取数据
                        if main_content:
                            # 查找所有标题
                            h_tags = main_content.find_all(['h2', 'h3', 'h4'])
                            for h_tag in h_tags:
                                title = h_tag.text.strip()
                                if any(keyword in title.lower() for keyword in ['maternal', 'pregnancy', 'mother', 'birth']):
                                    # 避免重复
                                    if not any(item['title'] == title for item in data):
                                        # 获取相关内容
                                        content = ''
                                        # 获取标题后的所有相邻段落
                                        siblings = h_tag.find_next_siblings(['p', 'ul', 'ol'])
                                        content_parts = []
                                        
                                        for sibling in siblings[:5]:  # 最多获取5个相邻元素
                                            if sibling.name == 'p':
                                                content_parts.append(sibling.text.strip())
                                            elif sibling.name in ['ul', 'ol']:
                                                list_items = sibling.find_all('li')
                                                for item in list_items[:3]:  # 最多获取3个列表项
                                                    content_parts.append('- ' + item.text.strip())
                                            
                                            # 如果遇到下一个标题，停止
                                            if sibling.name in ['h2', 'h3', 'h4']:
                                                break
                                        
                                        content = '\n'.join(content_parts)
                                        
                                        data.append({
                                            'source': 'CDC',
                                            'title': title,
                                            'content': content,
                                            'url': url,
                                            'category': 'content',
                                            'crawled_at': datetime.now().isoformat()
                                        })
                        
                        # 去重
                        unique_data = []
                        seen_titles = set()
                        for item in data:
                            if item['title'] not in seen_titles and len(item['title']) > 5:
                                seen_titles.add(item['title'])
                                unique_data.append(item)
                        
                        if unique_data:
                            logger.info(f"CDC数据爬取成功！获取了{len(unique_data)}条记录")
                            return unique_data
                
                except Exception as e:
                    logger.error(f"CDC爬取异常: {str(e)}")
            
            retry_count += 1
            wait_time = min(5 * retry_count, 30)  # 指数退避，最大30秒
            logger.info(f"CDC爬取失败，{wait_time}秒后重试...")
            time.sleep(wait_time)
        
        logger.warning("CDC数据爬取最终失败，尝试其他数据来源")
        return []
    
    def fetch_china_maternal_guidelines(self):
        """从中国国家卫健委网站爬取孕产妇保健指南，持续尝试直到成功获取数据"""
        max_retries = 10
        retry_count = 0
        
        # 尝试多个中国国家卫健委相关URL
        urls = [
            "http://www.nhc.gov.cn/yzygj/s7653pd/",
            "http://www.nhc.gov.cn/yzygj/s7659/",
            "http://www.nhc.gov.cn/xcs/yqfkdt/",
            "http://www.nhc.gov.cn/wjw/gfxwj/"
        ]
        
        # 中文关键过滤词，更全面的关键词列表
        maternal_keywords = ['孕', '产妇', '产前', '产后', '生育', '母婴', '产科', '妊娠', '分娩', '胎教', '育儿', '围产', '高危', '保健', '新生儿']
        
        while retry_count < max_retries:
            for url in urls:
                try:
                    logger.info(f"中国国家卫健委数据爬取尝试 {retry_count + 1}/{max_retries}, 正在访问: {url}")
                    response = self.request_manager.get_with_retry(url, timeout=15, max_retries=3)
                    
                    if response and response.status_code == 200:
                        # 设置正确的编码
                        response.encoding = 'utf-8'
                        soup = BeautifulSoup(response.text, 'html.parser')
                        data = []
                        
                        # 尝试多种方式查找列表元素
                        # 1. 查找常见的列表容器
                        list_containers = soup.find_all(['div', 'ul'], class_=['list', 'list-box', 'news-list', 'article-list', 'content-list'])
                        
                        # 2. 查找所有列表项
                        all_items = []
                        for container in list_containers:
                            items = container.find_all(['li', 'div'], class_=['list-item', 'item', 'news-item'])
                            all_items.extend(items)
                        
                        # 如果没有找到列表容器，查找所有链接
                        if not all_items:
                            all_links = soup.find_all('a')
                            for link in all_links:
                                parent = link.find_parent('li')
                                if parent:
                                    all_items.append(parent)
                        
                        # 提取数据
                        for item in all_items:
                            # 获取标题和链接
                            link_tag = item.find('a')
                            if link_tag:
                                title = link_tag.text.strip()
                                link = link_tag['href'] if link_tag.get('href') else ''
                                
                                # 检查是否与孕产妇相关
                                if title and any(keyword in title for keyword in maternal_keywords):
                                    # 构建完整URL
                                    if link and not link.startswith('http'):
                                        if link.startswith('/'):
                                            link = f"http://www.nhc.gov.cn{link}"
                                        else:
                                            link = url + ('' if url.endswith('/') else '/') + link
                                    
                                    # 提取发布日期
                                    date = ''
                                    # 尝试多种方式获取日期
                                    date_tags = item.find_all(['span', 'em', 'div'], class_=['date', 'time', 'pub-date'])
                                    if date_tags:
                                        date = date_tags[0].text.strip()
                                    else:
                                        # 尝试查找任何包含数字的span
                                        spans = item.find_all('span')
                                        for span in spans:
                                            span_text = span.text.strip()
                                            if any(char.isdigit() for char in span_text) and len(span_text) >= 5:
                                                date = span_text
                                                break
                                    
                                    # 如果没有找到日期，使用当前日期
                                    if not date:
                                        date = datetime.now().strftime('%Y-%m-%d')
                                    
                                    data.append({
                                        'source': '国家卫健委',
                                        'title': title,
                                        'content': '',  # 详情页内容可以在后续爬取
                                        'url': link,
                                        'category': 'guideline',
                                        'publish_date': date,
                                        'crawled_at': datetime.now().isoformat()
                                    })
                        
                        # 去重
                        unique_data = []
                        seen_titles = set()
                        for item in data:
                            if item['title'] not in seen_titles and len(item['title']) > 5:
                                seen_titles.add(item['title'])
                                unique_data.append(item)
                        
                        if unique_data:
                            logger.info(f"中国国家卫健委数据爬取成功！获取了{len(unique_data)}条记录")
                            return unique_data
                
                except Exception as e:
                    logger.error(f"中国国家卫健委爬取异常: {str(e)}")
            
            retry_count += 1
            wait_time = min(5 * retry_count, 30)  # 指数退避，最大30秒
            logger.info(f"中国国家卫健委爬取失败，{wait_time}秒后重试...")
            time.sleep(wait_time)
        
        logger.warning("中国国家卫健委数据爬取最终失败")
        return []
    
    def fetch_all_data(self):
        """爬取所有来源的数据"""
        logger.info("开始爬取所有来源的孕产妇健康数据")
        
        # 清空存储
        self.data_storage = []
        
        # 爬取各个来源
        logger.info("===== 开始爬取WHO数据 =====")
        who_data = self.fetch_who_maternal_data()
        self.data_storage.extend(who_data)
        
        # 避免过快爬取，增加延迟
        time.sleep(3)
        
        logger.info("===== 开始爬取CDC数据 =====")
        cdc_data = self.fetch_cdc_maternal_data()
        self.data_storage.extend(cdc_data)
        
        # 避免过快爬取，增加延迟
        time.sleep(3)
        
        logger.info("===== 开始爬取国家卫健委数据 =====")
        china_data = self.fetch_china_maternal_guidelines()
        self.data_storage.extend(china_data)
        
        logger.info(f"所有数据爬取完成，共获取{len(self.data_storage)}条数据")
        return self.data_storage
    
    def save_data(self, filename=None):
        """保存爬取的数据到JSON文件"""
        if not self.data_storage:
            logger.warning("没有数据可以保存")
            return False
        
        # 生成文件名
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"maternal_health_data_{timestamp}.json"
        
        # 完整路径
        file_path = os.path.join(self.output_dir, filename)
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.data_storage, f, ensure_ascii=False, indent=2)
            
            logger.info(f"成功保存{len(self.data_storage)}条数据到文件: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"保存数据时发生错误: {str(e)}")
            return False
    

    
    def run(self):
        """运行爬虫的完整流程"""
        try:
            logger.info("===== 开始运行孕产妇健康数据爬虫 =====")
            
            # 爬取数据 - 各fetch方法已经实现了持续重试机制
            self.fetch_all_data()
            
            # 保存数据
            if self.data_storage:
                logger.info(f"成功获取到{len(self.data_storage)}条数据")
                file_path = self.save_data()
                if file_path:
                    logger.info(f"爬虫运行完成，数据已保存到: {file_path}")
                    return file_path
                else:
                    logger.error("爬虫运行完成，但数据保存失败")
                    return None
            else:
                logger.error("爬虫运行完成，但未获取到任何数据！所有数据源均爬取失败")
                logger.error("请检查网络连接或网站访问限制")
                return None
                
        except KeyboardInterrupt:
            logger.info("爬虫被用户中断")
            # 只保存已获取的真实数据
            if self.data_storage:
                self.save_data("maternal_health_data_interrupted.json")
                logger.info(f"已保存{len(self.data_storage)}条已爬取的数据")
            else:
                logger.warning("中断时未获取到任何数据")
            return None
            
        except Exception as e:
            logger.error(f"爬虫运行时发生未预期的错误: {str(e)}")
            # 只保存已获取的真实数据
            if self.data_storage:
                self.save_data("maternal_health_data_error.json")
                logger.info(f"已保存{len(self.data_storage)}条已爬取的数据")
            return None
            
        finally:
            # 关闭请求管理器
            self.request_manager.close()
            logger.info("===== 爬虫运行结束 =====")

# 测试代码
if __name__ == "__main__":
    spider = MaternalDataSpider()
    result = spider.run()
    if result:
        print(f"爬虫运行成功，数据已保存到: {result}")
    else:
        print("爬虫运行失败")