import requests
import time
import random
import logging
from .robots_checker import RobotsChecker

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("spiders/request_manager.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RequestManager")

class RequestManager:
    """管理HTTP请求，处理请求头、延迟和重试逻辑"""
    
    def __init__(self):
        self.robots_checker = RobotsChecker()
        self.session = requests.Session()
        self.last_request_time = {}
        self.min_delay = 0.5  # 最小延迟时间（秒）
        self.max_delay = 2.0  # 最大延迟时间（秒）
        
        # 初始化默认请求头
        self.default_headers = {
            'User-Agent': 'MaternalHealthBot/1.0 (+http://maternal-health-system.com/bot)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0'
        }
        
        # 常见浏览器User-Agent列表，用于轮换
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36 Edg/90.0.818.66',
            'MaternalHealthBot/1.0 (+http://maternal-health-system.com/bot)'
        ]
    
    def get_random_user_agent(self):
        """随机选择一个User-Agent"""
        return random.choice(self.user_agents)
    
    def get_with_delay(self, url, **kwargs):
        """带延迟的GET请求，确保符合robots协议"""
        # 检查是否允许爬取
        if not self.robots_checker.is_allowed(url):
            logger.warning(f"根据robots.txt规则，不允许爬取URL: {url}")
            return None
        
        # 获取基础URL用于延迟计算
        from urllib.parse import urlparse
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        
        # 计算需要等待的时间
        current_time = time.time()
        last_time = self.last_request_time.get(base_url, 0)
        required_delay = max(self.robots_checker.get_crawl_delay(base_url), self.min_delay)
        
        if current_time - last_time < required_delay:
            wait_time = required_delay - (current_time - last_time)
            logger.info(f"等待{wait_time:.2f}秒后再请求URL: {url}")
            time.sleep(wait_time)
        
        # 更新最后请求时间
        self.last_request_time[base_url] = time.time()
        
        # 准备请求头
        headers = kwargs.pop('headers', {})
        # 添加默认请求头并轮换User-Agent
        headers['User-Agent'] = headers.get('User-Agent', self.get_random_user_agent())
        for key, value in self.default_headers.items():
            if key not in headers:
                headers[key] = value
        
        # 发送请求
        try:
            logger.info(f"发送GET请求到: {url}")
            response = self.session.get(url, headers=headers, **kwargs)
            
            # 检查响应状态
            if response.status_code == 200:
                logger.info(f"请求成功: {url}, 状态码: {response.status_code}")
                return response
            else:
                logger.warning(f"请求失败: {url}, 状态码: {response.status_code}")
                return response
                
        except requests.exceptions.RequestException as e:
            logger.error(f"请求异常: {url}, 错误: {str(e)}")
            return None
    
    def get_with_retry(self, url, max_retries=3, retry_delay=5, **kwargs):
        """带重试机制的GET请求"""
        retries = 0
        last_error = None
        
        while retries < max_retries:
            response = self.get_with_delay(url, **kwargs)
            
            if response is not None and response.status_code == 200:
                return response
            
            retries += 1
            wait_time = retry_delay * (2 ** (retries - 1))  # 指数退避
            
            if response is None:
                last_error = "请求失败，未收到响应"
            else:
                last_error = f"状态码: {response.status_code}"
                # 对于某些状态码，不进行重试
                if response.status_code in [400, 401, 403, 404]:
                    logger.warning(f"收到不可重试的状态码，停止重试: {response.status_code}, URL: {url}")
                    break
            
            logger.warning(f"第{retries}/{max_retries}次重试请求: {url}, 错误: {last_error}, 等待{wait_time}秒")
            time.sleep(wait_time)
        
        logger.error(f"所有重试均失败: {url}, 最后错误: {last_error}")
        return None
    
    def close(self):
        """关闭session"""
        self.session.close()
        logger.info("请求会话已关闭")

# 测试代码
if __name__ == "__main__":
    manager = RequestManager()
    
    # 测试请求
    test_urls = [
        "https://www.who.int/health-topics/maternal-health",
        "https://www.cdc.gov/reproductivehealth/maternalinfanthealth/index.htm"
    ]
    
    for url in test_urls:
        print(f"测试URL: {url}")
        response = manager.get_with_retry(url, timeout=10)
        if response and response.status_code == 200:
            print(f"请求成功，内容长度: {len(response.text)}字符")
            # 简单解析标题
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            title = soup.find('title')
            if title:
                print(f"页面标题: {title.text.strip()}")
        else:
            print(f"请求失败")
        print("---")
    
    manager.close()