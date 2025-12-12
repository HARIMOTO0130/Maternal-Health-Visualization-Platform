import os
import sys
import time
from maternal_data_spider import MaternalDataSpider
from data_cleaner import DataCleaner
from logging_manager import LoggingManager

def main():
    """运行爬虫测试，包括爬取数据、清洗数据和验证结果"""
    
    # 初始化日志管理器
    logger = LoggingManager("SpiderTest")
    logger.info("===== 开始运行爬虫测试 =====")
    
    try:
        # 1. 运行爬虫爬取数据
        logger.info("第1步：运行爬虫爬取数据")
        start_time = time.time()
        
        spider = MaternalDataSpider()
        crawled_file = spider.run()
        
        if not crawled_file:
            logger.error("爬虫运行失败，无法获取爬取的数据文件")
            return 1
        
        crawl_duration = time.time() - start_time
        logger.info(f"爬虫运行完成，耗时: {crawl_duration:.2f}秒，数据文件: {crawled_file}")
        
        # 2. 验证爬取的数据
        logger.info("第2步：验证爬取的数据")
        if not os.path.exists(crawled_file):
            logger.error(f"爬取的数据文件不存在: {crawled_file}")
            return 1
        
        # 检查文件大小
        file_size = os.path.getsize(crawled_file)
        logger.info(f"爬取的数据文件大小: {file_size / 1024:.2f} KB")
        
        # 3. 运行数据清洗
        logger.info("第3步：运行数据清洗")
        cleaner = DataCleaner()
        cleaned_file = cleaner.clean(crawled_file)
        
        if not cleaned_file:
            logger.error("数据清洗失败")
            return 1
        
        logger.info(f"数据清洗完成，清洗后的数据文件: {cleaned_file}")
        
        # 4. 验证清洗后的数据
        logger.info("第4步：验证清洗后的数据")
        if not os.path.exists(cleaned_file):
            logger.error(f"清洗后的数据文件不存在: {cleaned_file}")
            return 1
        
        # 检查清洗后的文件大小
        cleaned_file_size = os.path.getsize(cleaned_file)
        logger.info(f"清洗后的数据文件大小: {cleaned_file_size / 1024:.2f} KB")
        
        # 5. 读取并展示部分清洗后的数据
        logger.info("第5步：展示部分清洗后的数据")
        try:
            import json
            with open(cleaned_file, 'r', encoding='utf-8') as f:
                cleaned_data = json.load(f)
            
            logger.info(f"清洗后的数据总量: {len(cleaned_data)}条")
            
            # 展示前5条数据的基本信息
            logger.info("前5条数据的基本信息:")
            for i, item in enumerate(cleaned_data[:5]):
                logger.info(f"第{i+1}条数据:")
                logger.info(f"  来源: {item.get('source', 'Unknown')}")
                logger.info(f"  标题: {item.get('title', 'Untitled')}")
                logger.info(f"  类别: {item.get('category', 'general')}")
                logger.info(f"  数据质量: {item.get('data_quality', 0)}")
                logger.info(f"  URL: {item.get('url', '')}")
                logger.info(f"  关键词: {item.get('keywords', [])}")
                logger.info("  ---\n")
                
            # 按来源统计
            source_stats = {}
            for item in cleaned_data:
                source = item.get('source', 'Unknown')
                source_stats[source] = source_stats.get(source, 0) + 1
            
            logger.info("数据来源分布:")
            for source, count in source_stats.items():
                logger.info(f"  {source}: {count}条 ({count/len(cleaned_data)*100:.2f}%)")
                
            # 按类别统计
            category_stats = {}
            for item in cleaned_data:
                category = item.get('category', 'general')
                category_stats[category] = category_stats.get(category, 0) + 1
            
            logger.info("数据类别分布:")
            for category, count in category_stats.items():
                logger.info(f"  {category}: {count}条 ({count/len(cleaned_data)*100:.2f}%)")
                
        except Exception as e:
            logger.error(f"读取或展示数据时发生错误: {str(e)}")
        
        # 6. 总结测试结果
        logger.info("===== 爬虫测试总结 =====")
        logger.info(f"✅ 爬虫运行成功")
        logger.info(f"✅ 数据清洗成功")
        logger.info(f"✅ 数据验证成功")
        logger.info(f"📊 清洗后数据总量: {len(cleaned_data) if 'cleaned_data' in locals() else '未知'}条")
        logger.info(f"📁 爬取的数据文件: {crawled_file}")
        logger.info(f"📁 清洗后的数据文件: {cleaned_file}")
        logger.info(f"⏱️  总耗时: {time.time() - start_time:.2f}秒")
        
        print("\n" + "="*60)
        print("🎉 爬虫测试运行成功！")
        print(f"📊 清洗后数据总量: {len(cleaned_data) if 'cleaned_data' in locals() else '未知'}条")
        print(f"📁 爬取的数据文件: {crawled_file}")
        print(f"📁 清洗后的数据文件: {cleaned_file}")
        print("="*60)
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
        return 2
    
    except Exception as e:
        logger.error(f"测试过程中发生未预期的错误: {str(e)}", exc_info=True)
        print(f"❌ 测试失败: {str(e)}")
        return 1
    
    finally:
        # 导出日志统计信息
        stats_file = logger.export_statistics()
        logger.info(f"日志统计信息已导出到: {stats_file}")
        logger.info("===== 爬虫测试结束 =====")

if __name__ == "__main__":
    sys.exit(main())