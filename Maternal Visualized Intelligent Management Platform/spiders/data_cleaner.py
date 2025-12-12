import json
import re
import logging
from datetime import datetime
from difflib import SequenceMatcher
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("spiders/data_cleaner.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("DataCleaner")

class DataCleaner:
    """孕产妇健康数据清洗器，用于处理爬取到的原始数据"""
    
    def __init__(self):
        self.cleaned_data = []
        self.input_dir = "data/crawled"
        self.output_dir = "data/cleaned"
        # 确保目录存在
        os.makedirs(self.output_dir, exist_ok=True)
    
    def load_data(self, file_path):
        """加载爬取的原始数据文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"成功加载数据文件: {file_path}，共{len(data)}条记录")
            return data
        except Exception as e:
            logger.error(f"加载数据文件{file_path}时发生错误: {str(e)}")
            return []
    
    def remove_duplicates(self, data, threshold=0.85):
        """移除重复的数据，基于标题和内容的相似度"""
        if not data:
            return []
        
        logger.info(f"开始去重处理，初始数据量: {len(data)}")
        unique_data = []
        checked_indices = set()
        
        for i in range(len(data)):
            if i in checked_indices:
                continue
                
            current = data[i]
            is_duplicate = False
            
            # 检查与已添加的唯一数据是否重复
            for j in range(len(unique_data)):
                existing = unique_data[j]
                
                # 计算标题相似度
                title_similarity = self._calculate_similarity(
                    current.get('title', ''), 
                    existing.get('title', '')
                )
                
                # 计算内容相似度（如果都有内容的话）
                content_similarity = 0
                if current.get('content', '') and existing.get('content', ''):
                    content_similarity = self._calculate_similarity(
                        current.get('content', ''), 
                        existing.get('content', '')
                    )
                
                # 如果标题非常相似或者内容非常相似，则视为重复
                if title_similarity > threshold or content_similarity > threshold:
                    is_duplicate = True
                    logger.debug(f"发现重复数据: '{current.get('title', 'No Title')}'")
                    break
            
            # 检查与未处理的数据是否重复
            if not is_duplicate:
                for j in range(i + 1, len(data)):
                    if j in checked_indices:
                        continue
                        
                    other = data[j]
                    
                    # 计算标题相似度
                    title_similarity = self._calculate_similarity(
                        current.get('title', ''), 
                        other.get('title', '')
                    )
                    
                    # 计算内容相似度
                    content_similarity = 0
                    if current.get('content', '') and other.get('content', ''):
                        content_similarity = self._calculate_similarity(
                            current.get('content', ''), 
                            other.get('content', '')
                        )
                    
                    # 如果标题或内容相似度高于阈值，则视为重复
                    if title_similarity > threshold or content_similarity > threshold:
                        checked_indices.add(j)
                        logger.debug(f"标记重复数据索引: {j}")
                
                # 添加到唯一数据列表
                unique_data.append(current)
        
        logger.info(f"去重完成，去重后数据量: {len(unique_data)}，移除了{len(data) - len(unique_data)}条重复记录")
        return unique_data
    
    def _calculate_similarity(self, text1, text2):
        """计算两个文本的相似度"""
        if not text1 or not text2:
            return 0
        return SequenceMatcher(None, text1, text2).ratio()
    
    def clean_text(self, text):
        """清理文本内容，去除多余的空白字符和特殊符号"""
        if not text:
            return ""
        
        # 移除多余的空白字符（包括换行符、制表符等）
        cleaned = re.sub(r'\s+', ' ', text)
        
        # 去除首尾空白字符
        cleaned = cleaned.strip()
        
        # 移除HTML实体（如果存在）
        html_entities = {
            '&nbsp;': ' ', '&lt;': '<', '&gt;': '>', 
            '&amp;': '&', '&quot;': '"', '&#39;': "'"
        }
        for entity, replacement in html_entities.items():
            cleaned = cleaned.replace(entity, replacement)
        
        # 移除一些常见的特殊字符序列
        cleaned = re.sub(r'\\[rn\\]', ' ', cleaned)
        
        return cleaned
    
    def standardize_data(self, data):
        """标准化数据格式，确保所有必要字段都存在且格式正确"""
        if not data:
            return []
        
        logger.info(f"开始标准化数据，处理{len(data)}条记录")
        standardized = []
        
        required_fields = ['source', 'title', 'content', 'url', 'category', 'crawled_at']
        
        for item in data:
            standardized_item = {}
            
            # 清理并添加必要字段
            for field in required_fields:
                if field in item:
                    if isinstance(item[field], str):
                        standardized_item[field] = self.clean_text(item[field])
                    else:
                        standardized_item[field] = item[field]
                else:
                    # 设置默认值
                    if field == 'source':
                        standardized_item[field] = 'Unknown'
                    elif field == 'title':
                        standardized_item[field] = 'Untitled'
                    elif field == 'content':
                        standardized_item[field] = ''
                    elif field == 'url':
                        standardized_item[field] = ''
                    elif field == 'category':
                        standardized_item[field] = 'general'
                    elif field == 'crawled_at':
                        standardized_item[field] = datetime.now().isoformat()
            
            # 标准化日期格式
            if 'publish_date' in item:
                standardized_item['publish_date'] = self._standardize_date(item['publish_date'])
            
            # 添加数据质量指标
            standardized_item['data_quality'] = self._assess_data_quality(standardized_item)
            
            # 添加处理时间戳
            standardized_item['processed_at'] = datetime.now().isoformat()
            
            standardized.append(standardized_item)
        
        logger.info(f"数据标准化完成")
        return standardized
    
    def _standardize_date(self, date_str):
        """标准化日期格式"""
        if not date_str:
            return None
        
        # 尝试解析各种日期格式
        date_formats = [
            '%Y-%m-%d', '%Y/%m/%d', '%d-%m-%Y', '%d/%m/%Y',
            '%Y年%m月%d日', '%Y-%m', '%Y/%m'
        ]
        
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        # 如果无法解析，返回原始字符串
        return date_str
    
    def _assess_data_quality(self, item):
        """评估数据质量，返回一个质量评分（0-100）"""
        score = 100
        
        # 检查关键字段是否为空
        if not item.get('title', '').strip():
            score -= 30
        if not item.get('content', '').strip():
            score -= 40
        if not item.get('url', '').strip():
            score -= 20
        
        # 检查内容长度
        content_length = len(item.get('content', '').strip())
        if content_length == 0:
            score -= 30
        elif content_length < 50:
            score -= 20
        elif content_length < 100:
            score -= 10
        
        # 确保分数在0-100范围内
        return max(0, min(100, score))
    
    def extract_keywords(self, data, max_keywords=10):
        """为每条数据提取关键词"""
        if not data:
            return []
        
        logger.info(f"开始提取关键词")
        
        # 定义孕产妇健康领域的常见关键词
        maternal_keywords = {
            '健康': 'health', '孕产妇': 'maternal', '妊娠': 'pregnancy',
            '分娩': 'delivery', '产前': 'antenatal', '产后': 'postnatal',
            '风险': 'risk', '预防': 'prevention', '护理': 'care',
            '营养': 'nutrition', '筛查': 'screening', '检查': 'examination',
            '并发症': 'complications', '死亡率': 'mortality', '婴儿': 'infant',
            '新生儿': 'newborn', ' breastfeeding': 'breastfeeding',
            '指南': 'guidelines', '政策': 'policy', '干预': 'intervention',
            '疫苗': 'vaccine', '教育': 'education', '支持': 'support',
            'mental health': '心理健康', 'antenatal care': '产前护理',
            'postnatal care': '产后护理', 'maternal mortality': '孕产妇死亡率',
            'infant mortality': '婴儿死亡率', 'birth defects': '出生缺陷',
            'premature birth': '早产', 'low birth weight': '低出生体重',
            'gestational diabetes': '妊娠期糖尿病', 'hypertension': '高血压'
        }
        
        # 关键词频率统计
        keyword_stats = {}
        
        for item in data:
            keywords = set()
            text = f"{item.get('title', '')} {item.get('content', '')}"
            
            # 提取关键词
            for zh_keyword, en_keyword in maternal_keywords.items():
                if zh_keyword in text or en_keyword.lower() in text.lower():
                    keywords.add(zh_keyword)
                    keywords.add(en_keyword)
            
            # 统计关键词频率
            for keyword in keywords:
                keyword_stats[keyword] = keyword_stats.get(keyword, 0) + 1
            
            # 添加关键词到数据项
            item['keywords'] = list(keywords)
        
        # 记录关键词统计信息
        sorted_keywords = sorted(keyword_stats.items(), key=lambda x: x[1], reverse=True)
        logger.info(f"关键词提取完成，最常见的{min(max_keywords, len(sorted_keywords))}个关键词:")
        for i, (keyword, count) in enumerate(sorted_keywords[:max_keywords]):
            logger.info(f"  {i+1}. {keyword}: {count}次")
        
        return data
    
    def clean(self, input_file_path=None, output_file_path=None):
        """执行完整的数据清洗流程"""
        try:
            logger.info("===== 开始执行数据清洗流程 =====")
            
            # 如果没有指定输入文件，查找最新的爬取数据文件
            if not input_file_path:
                input_file_path = self._find_latest_crawled_file()
                if not input_file_path:
                    logger.error("找不到可用的爬取数据文件")
                    return None
            
            logger.info(f"使用输入文件: {input_file_path}")
            
            # 1. 加载数据
            raw_data = self.load_data(input_file_path)
            if not raw_data:
                logger.error("无法加载数据，清洗流程终止")
                return None
            
            # 2. 去重
            unique_data = self.remove_duplicates(raw_data)
            
            # 3. 标准化数据格式
            standardized_data = self.standardize_data(unique_data)
            
            # 4. 提取关键词
            enriched_data = self.extract_keywords(standardized_data)
            
            # 5. 按数据质量和来源进行筛选
            filtered_data = self.filter_low_quality_data(enriched_data, min_quality_score=20)
            
            # 6. 保存清洗后的数据
            self.cleaned_data = filtered_data
            
            if not output_file_path:
                # 生成输出文件名
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file_path = os.path.join(self.output_dir, f"cleaned_maternal_data_{timestamp}.json")
            
            # 保存数据
            saved_path = self.save_cleaned_data(output_file_path)
            
            if saved_path:
                logger.info(f"数据清洗流程完成，清洗后的数据已保存到: {saved_path}")
                logger.info(f"清洗后数据量: {len(filtered_data)}条")
                
                # 输出清洗统计信息
                self._print_cleaning_statistics(raw_data, filtered_data)
                
                return saved_path
            else:
                logger.error("数据清洗完成，但保存失败")
                return None
                
        except Exception as e:
            logger.error(f"数据清洗过程中发生错误: {str(e)}")
            return None
    
    def filter_low_quality_data(self, data, min_quality_score=20):
        """过滤低质量数据"""
        if not data:
            return []
        
        filtered = [item for item in data if item.get('data_quality', 0) >= min_quality_score]
        logger.info(f"过滤低质量数据，质量阈值: {min_quality_score}，过滤前: {len(data)}条，过滤后: {len(filtered)}条")
        return filtered
    
    def save_cleaned_data(self, file_path):
        """保存清洗后的数据"""
        if not self.cleaned_data:
            logger.warning("没有清洗后的数据可以保存")
            return False
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.cleaned_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"成功保存{len(self.cleaned_data)}条清洗后的数据到文件: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"保存清洗后的数据时发生错误: {str(e)}")
            return False
    
    def _find_latest_crawled_file(self):
        """查找最新的爬取数据文件"""
        try:
            files = [f for f in os.listdir(self.input_dir) if f.startswith('maternal_health_data_') and f.endswith('.json')]
            if not files:
                return None
            
            # 按修改时间排序，获取最新的文件
            files.sort(key=lambda x: os.path.getmtime(os.path.join(self.input_dir, x)), reverse=True)
            return os.path.join(self.input_dir, files[0])
            
        except Exception as e:
            logger.error(f"查找最新爬取文件时发生错误: {str(e)}")
            return None
    
    def _print_cleaning_statistics(self, raw_data, cleaned_data):
        """打印数据清洗统计信息"""
        logger.info("===== 数据清洗统计信息 =====")
        logger.info(f"原始数据条数: {len(raw_data)}")
        logger.info(f"清洗后数据条数: {len(cleaned_data)}")
        logger.info(f"数据保留率: {len(cleaned_data) / len(raw_data) * 100:.2f}%")
        
        # 按来源统计
        source_stats = {}
        for item in cleaned_data:
            source = item.get('source', 'Unknown')
            source_stats[source] = source_stats.get(source, 0) + 1
        
        logger.info("按来源分布:")
        for source, count in source_stats.items():
            percentage = count / len(cleaned_data) * 100
            logger.info(f"  {source}: {count}条 ({percentage:.2f}%)")
        
        # 按类别统计
        category_stats = {}
        for item in cleaned_data:
            category = item.get('category', 'general')
            category_stats[category] = category_stats.get(category, 0) + 1
        
        logger.info("按数据类别分布:")
        for category, count in category_stats.items():
            percentage = count / len(cleaned_data) * 100
            logger.info(f"  {category}: {count}条 ({percentage:.2f}%)")

# 测试代码
if __name__ == "__main__":
    cleaner = DataCleaner()
    # 尝试自动查找最新的爬取数据文件并进行清洗
    result = cleaner.clean()
    if result:
        print(f"数据清洗成功，结果已保存到: {result}")
    else:
        print("数据清洗失败")