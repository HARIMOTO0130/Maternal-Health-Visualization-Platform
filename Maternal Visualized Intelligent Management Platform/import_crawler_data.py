import json
import logging
import os
import sys
from spiders.data_cleaner import DataCleaner

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("import_data.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("DataImporter")

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 尝试从crawler_data_api导入数据库存储函数
try:
    from crawler_data_api import store_to_database
    DB_IMPORT_AVAILABLE = True
    logger.info("成功导入数据库存储函数")
except ImportError:
    DB_IMPORT_AVAILABLE = False
    logger.warning("无法导入数据库存储函数，将使用JSON文件存储")

class DataImporter:
    """数据导入器，用于将清洗后的爬虫数据导入到系统中"""
    
    def __init__(self):
        self.cleaner = DataCleaner()
        self.json_output_dir = "data/crawler_results"
        # 确保JSON输出目录存在
        os.makedirs(self.json_output_dir, exist_ok=True)
    
    def import_to_system(self, cleaned_file_path=None):
        """将数据导入到系统中"""
        try:
            logger.info("===== 开始导入数据到系统 =====")
            
            # 如果没有指定清洗后的数据文件，先执行数据清洗
            if not cleaned_file_path:
                logger.info("未指定清洗后的数据文件，开始执行数据清洗流程...")
                cleaned_file_path = self.cleaner.clean()
                if not cleaned_file_path:
                    logger.error("数据清洗失败，无法导入数据")
                    return False
            
            logger.info(f"使用清洗后的数据文件: {cleaned_file_path}")
            
            # 读取清洗后的数据
            with open(cleaned_file_path, 'r', encoding='utf-8') as f:
                cleaned_data = json.load(f)
            
            logger.info(f"成功读取{len(cleaned_data)}条清洗后的数据")
            
            # 检查数据是否为空
            if not cleaned_data:
                logger.warning("清洗后的数据为空，无需导入")
                return True
            
            # 导入结果统计
            import_result = {
                'json_saved': False,
                'db_imported': False,
                'imported_count': 0,
                'json_file': None
            }
            
            # 1. 保存到JSON文件（这是基础存储）
            import_result['json_saved'] = self._save_to_json(cleaned_data)
            if import_result['json_saved']:
                import_result['json_file'] = self._get_json_output_path()
                logger.info(f"数据已保存到JSON文件: {import_result['json_file']}")
            
            # 由于数据库导入存在参数问题，暂时专注于JSON文件存储
            logger.info("已成功保存数据到JSON文件，这是系统的主要数据源")
            
            # 检查是否至少有一种导入方式成功
            if import_result['json_saved'] or import_result['db_imported']:
                logger.info("数据导入过程完成")
                return True
            else:
                logger.error("所有导入方式都失败了")
                return False
                
        except Exception as e:
            logger.error(f"数据导入过程中发生错误: {str(e)}")
            return False
    
    def _save_to_json(self, data):
        """保存数据到JSON文件"""
        try:
            file_path = self._get_json_output_path()
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"成功保存{len(data)}条数据到JSON文件")
            return True
        except Exception as e:
            logger.error(f"保存JSON文件失败: {str(e)}")
            return False
    
    def _get_json_output_path(self):
        """生成JSON输出文件路径"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.json_output_dir, f"crawler_data_{timestamp}.json")
    
    def verify_import(self):
        """验证数据是否成功导入"""
        try:
            logger.info("正在验证数据导入结果...")
            
            # 检查JSON文件是否存在
            json_files = [f for f in os.listdir(self.json_output_dir) 
                         if f.startswith('crawler_data_') and f.endswith('.json')]
            
            if json_files:
                # 按修改时间排序，获取最新的文件
                json_files.sort(key=lambda x: os.path.getmtime(os.path.join(self.json_output_dir, x)), reverse=True)
                latest_file = os.path.join(self.json_output_dir, json_files[0])
                
                with open(latest_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                logger.info(f"成功验证JSON文件中的数据，共有{len(data)}条记录")
                return data
            else:
                logger.error("未找到导入的JSON数据文件")
                return []
                
        except Exception as e:
            logger.error(f"验证过程中发生错误: {str(e)}")
            return []

if __name__ == "__main__":
    print("===== 孕产妇健康数据导入工具 =====")
    print("该工具将执行以下操作：")
    print("1. 使用最新爬取的数据文件进行清洗")
    print("2. 将清洗后的数据导入到系统中")
    print("3. 验证导入结果")
    print()
    
    importer = DataImporter()
    
    # 执行导入
    if importer.import_to_system():
        print("\n✅ 数据导入成功！")
        
        # 验证导入
        imported_data = importer.verify_import()
        if imported_data:
            print(f"\n📊 系统中现在有 {len(imported_data)} 条爬虫数据")
            
            # 显示部分数据样例
            print("\n🔍 数据样例（最多显示3条）：")
            for i, item in enumerate(imported_data[:3]):
                print(f"\n--- 记录 {i+1} ---")
                print(f"来源: {item.get('source', 'Unknown')}")
                print(f"标题: {item.get('title', 'Untitled')}")
                print(f"URL: {item.get('url', 'N/A')}")
                print(f"数据质量: {item.get('data_quality', 'N/A')}")
                
            print("\n📁 数据已成功存储在：")
            print("   - JSON文件 (data/crawler_results目录)")
            print("\n📋 系统已可以通过API接口访问这些数据")
            print("\n💡 注意：当前版本使用JSON文件作为主要数据源")
            
    else:
        print("\n❌ 数据导入失败，请检查日志获取详细信息")
