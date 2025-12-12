import requests
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import time
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("spiders/robot_checker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RobotsChecker")

class RobotsChecker:
    """检查网站robots.txt文件，确保爬虫行为合法合规"""
    
    def __init__(self, user_agent="MaternalHealthBot/1.0 (+http://maternal-health-system.com/bot)"):
        self.user_agent = user_agent
        self.cache = {}
        self.cache_timeout = 3600  # 缓存1小时
        
    def get_robots_url(self, base_url):
        """获取网站的robots.txt URL"""
        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    
    def is_allowed(self, url):
        """检查URL是否允许被爬取"""
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = self.get_robots_url(base_url)
        
        # 检查缓存
        if robots_url in self.cache:
            cached_data, timestamp = self.cache[robots_url]
            if time.time() - timestamp < self.cache_timeout:
                logger.info(f"使用缓存的robots.txt规则: {robots_url}")
                return self._check_allowed(url, cached_data)
        
        # 获取robots.txt内容
        try:
            headers = {'User-Agent': self.user_agent}
            # 合规请求，延迟时间适中
            time.sleep(1)
            response = requests.get(robots_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                robots_content = response.text
                # 更新缓存
                self.cache[robots_url] = (robots_content, time.time())
                logger.info(f"成功获取并缓存robots.txt: {robots_url}")
                return self._check_allowed(url, robots_content)
            elif response.status_code == 404:
                # 没有robots.txt，通常认为可以爬取，但仍需谨慎
                logger.info(f"网站没有robots.txt: {robots_url}")
                return True
            else:
                logger.warning(f"获取robots.txt失败，状态码: {response.status_code}, URL: {robots_url}")
                # 失败时保守处理，默认不允许
                return False
                
        except Exception as e:
            logger.error(f"检查robots.txt时发生错误: {str(e)}, URL: {robots_url}")
            # 异常时保守处理，默认不允许
            return False
    
    def _check_allowed(self, url, robots_content):
        """解析robots.txt并检查URL是否允许"""
        lines = robots_content.strip().split('\n')
        user_agent_rules = {}
        current_user_agent = None
        
        # 解析robots.txt
        for line in lines:
            line = line.strip()
            if line.startswith('User-agent:'):
                agent = line.split(':', 1)[1].strip()
                current_user_agent = agent.lower()
                if current_user_agent not in user_agent_rules:
                    user_agent_rules[current_user_agent] = []
            elif line.startswith('Disallow:') and current_user_agent is not None:
                path = line.split(':', 1)[1].strip()
                user_agent_rules[current_user_agent].append(('disallow', path))
            elif line.startswith('Allow:') and current_user_agent is not None:
                path = line.split(':', 1)[1].strip()
                user_agent_rules[current_user_agent].append(('allow', path))
        
        # 检查是否允许爬取该URL
        parsed_url = urlparse(url)
        url_path = parsed_url.path
        
        # 优先检查特定User-Agent规则
        if self.user_agent.lower() in user_agent_rules:
            for rule_type, path in user_agent_rules[self.user_agent.lower()]:
                if path == '' and rule_type == 'disallow':
                    continue  # 空Disallow表示允许
                if url_path.startswith(path):
                    return rule_type == 'allow'
        
        # 检查通用规则 (*)
        if '*' in user_agent_rules:
            for rule_type, path in user_agent_rules['*']:
                if path == '' and rule_type == 'disallow':
                    continue  # 空Disallow表示允许
                if url_path.startswith(path):
                    return rule_type == 'allow'
        
        # 没有明确规则时默认允许
        return True
    
    def get_crawl_delay(self, base_url):
        """获取网站建议的抓取延迟时间"""
        robots_url = self.get_robots_url(base_url)
        
        # 使用缓存
        if robots_url in self.cache:
            robots_content, _ = self.cache[robots_url]
        else:
            try:
                headers = {'User-Agent': self.user_agent}
                time.sleep(1)
                response = requests.get(robots_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    robots_content = response.text
                    self.cache[robots_url] = (robots_content, time.time())
                else:
                    return 1.0  # 默认延迟1秒
            except:
                return 1.0  # 默认延迟1秒
        
        # 解析Crawl-delay
        lines = robots_content.strip().split('\n')
        in_general_section = False
        
        for line in lines:
            line = line.strip()
            if line.lower().startswith('user-agent: *'):
                in_general_section = True
            elif line.lower().startswith('user-agent:'):
                in_general_section = False
            elif line.lower().startswith('crawl-delay:') and in_general_section:
                try:
                    delay = float(line.split(':', 1)[1].strip())
                    logger.info(f"网站建议的抓取延迟: {delay}秒, URL: {robots_url}")
                    return delay
                except:
                    pass
        
        return 1.0  # 默认延迟1秒

# 测试代码
if __name__ == "__main__":
    checker = RobotsChecker()
    
    # 测试几个公共卫生网站
    test_urls = [
        "https://www.who.int/health-topics/maternal-health",
        "https://www.cdc.gov/reproductivehealth/maternalinfanthealth/index.htm"
    ]
    
    for url in test_urls:
        allowed = checker.is_allowed(url)
        delay = checker.get_crawl_delay(url)
        print(f"URL: {url}")
        print(f"允许爬取: {allowed}")
        print(f"建议延迟: {delay}秒")
        print("---")