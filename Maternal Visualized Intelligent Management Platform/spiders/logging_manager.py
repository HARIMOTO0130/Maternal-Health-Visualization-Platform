import logging
import os
import time
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from datetime import datetime
import json

class LoggingManager:
    """高级日志管理器，为爬虫系统提供统一的日志记录功能"""
    
    # 日志级别映射
    LEVEL_MAP = {
        'debug': logging.DEBUG,
        'info': logging.INFO,
        'warning': logging.WARNING,
        'error': logging.ERROR,
        'critical': logging.CRITICAL
    }
    
    def __init__(self, name="MaternalSpider", log_dir="logs"):
        self.name = name
        self.log_dir = log_dir
        self.logger = None
        self.log_history = []
        self.max_history_size = 1000  # 最多保存的日志记录数
        
        # 确保日志目录存在
        os.makedirs(self.log_dir, exist_ok=True)
        
        # 初始化日志配置
        self._setup_logger()
    
    def _setup_logger(self):
        """配置日志记录器"""
        logger = logging.getLogger(self.name)
        logger.setLevel(logging.DEBUG)  # 设置最低日志级别
        logger.propagate = False  # 防止日志重复输出
        
        # 清除现有的处理器（如果有）
        if logger.handlers:
            logger.handlers.clear()
        
        # 1. 配置控制台日志处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)  # 控制台只输出INFO及以上级别
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        # 2. 配置主日志文件处理器（按大小轮转）
        main_log_path = os.path.join(self.log_dir, f"{self.name.lower().replace(' ', '_')}.log")
        file_handler = RotatingFileHandler(
            main_log_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,  # 保留5个备份
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)  # 文件记录所有级别的日志
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # 3. 配置错误日志文件处理器（单独记录错误）
        error_log_path = os.path.join(self.log_dir, f"{self.name.lower().replace(' ', '_')}_error.log")
        error_handler = RotatingFileHandler(
            error_log_path,
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)  # 只记录ERROR及以上级别
        error_handler.setFormatter(file_formatter)
        logger.addHandler(error_handler)
        
        # 4. 配置每日轮转日志处理器
        daily_log_path = os.path.join(self.log_dir, f"{self.name.lower().replace(' ', '_')}_daily.log")
        daily_handler = TimedRotatingFileHandler(
            daily_log_path,
            when='midnight',  # 每天午夜轮转
            interval=1,
            backupCount=7,  # 保留7天
            encoding='utf-8'
        )
        daily_handler.setLevel(logging.INFO)
        daily_handler.setFormatter(file_formatter)
        logger.addHandler(daily_handler)
        
        self.logger = logger
        self.logger.info("日志管理器初始化完成")
    
    def debug(self, message, extra=None):
        """记录调试日志"""
        if extra:
            self.logger.debug(message, extra=extra)
        else:
            self.logger.debug(message)
        self._record_to_history('DEBUG', message, extra)
    
    def info(self, message, extra=None):
        """记录信息日志"""
        if extra:
            self.logger.info(message, extra=extra)
        else:
            self.logger.info(message)
        self._record_to_history('INFO', message, extra)
    
    def warning(self, message, extra=None):
        """记录警告日志"""
        if extra:
            self.logger.warning(message, extra=extra)
        else:
            self.logger.warning(message)
        self._record_to_history('WARNING', message, extra)
    
    def error(self, message, extra=None, exc_info=False):
        """记录错误日志"""
        if extra:
            self.logger.error(message, extra=extra, exc_info=exc_info)
        else:
            self.logger.error(message, exc_info=exc_info)
        self._record_to_history('ERROR', message, extra)
    
    def critical(self, message, extra=None, exc_info=True):
        """记录严重错误日志"""
        if extra:
            self.logger.critical(message, extra=extra, exc_info=exc_info)
        else:
            self.logger.critical(message, exc_info=exc_info)
        self._record_to_history('CRITICAL', message, extra)
    
    def _record_to_history(self, level, message, extra):
        """记录日志到历史记录中"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'message': message
        }
        
        if extra:
            log_entry['extra'] = extra
        
        # 添加到历史记录
        self.log_history.append(log_entry)
        
        # 保持历史记录大小在限制内
        if len(self.log_history) > self.max_history_size:
            self.log_history = self.log_history[-self.max_history_size:]
    
    def get_log_history(self, level=None, limit=100):
        """获取日志历史记录"""
        if level:
            filtered = [entry for entry in self.log_history if entry['level'] == level.upper()]
            return filtered[-limit:]
        else:
            return self.log_history[-limit:]
    
    def save_log_history(self, file_path=None):
        """保存日志历史记录到文件"""
        if not file_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(self.log_dir, f"log_history_{timestamp}.json")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.log_history, f, ensure_ascii=False, indent=2)
            self.info(f"日志历史记录已保存到: {file_path}")
            return file_path
        except Exception as e:
            self.error(f"保存日志历史记录时发生错误: {str(e)}")
            return None
    
    def log_request(self, url, status_code, response_time, method='GET', **kwargs):
        """记录HTTP请求信息"""
        extra = {
            'url': url,
            'method': method,
            'status_code': status_code,
            'response_time_ms': response_time,
            **kwargs
        }
        
        if status_code >= 500:
            self.error(f"请求失败: {url}, 状态码: {status_code}, 响应时间: {response_time}ms", extra=extra)
        elif status_code >= 400:
            self.warning(f"请求问题: {url}, 状态码: {status_code}, 响应时间: {response_time}ms", extra=extra)
        else:
            self.info(f"请求成功: {url}, 状态码: {status_code}, 响应时间: {response_time}ms", extra=extra)
    
    def log_spider_progress(self, spider_name, total_items, processed_items, failed_items=0, **kwargs):
        """记录爬虫进度信息"""
        progress_percent = (processed_items / total_items * 100) if total_items > 0 else 0
        extra = {
            'spider_name': spider_name,
            'total_items': total_items,
            'processed_items': processed_items,
            'failed_items': failed_items,
            'progress_percent': round(progress_percent, 2),
            **kwargs
        }
        
        self.info(
            f"爬虫进度 [{spider_name}]: {processed_items}/{total_items} ({progress_percent:.2f}%), 失败: {failed_items}",
            extra=extra
        )
    
    def log_data_processing(self, process_name, input_count, output_count, duration=None, **kwargs):
        """记录数据处理信息"""
        extra = {
            'process_name': process_name,
            'input_count': input_count,
            'output_count': output_count,
            **kwargs
        }
        
        if duration:
            extra['duration_seconds'] = duration
            message = f"数据处理 [{process_name}]: 输入 {input_count}, 输出 {output_count}, 耗时 {duration:.2f}秒"
        else:
            message = f"数据处理 [{process_name}]: 输入 {input_count}, 输出 {output_count}"
        
        self.info(message, extra=extra)
    
    def log_error_with_context(self, error_message, error_type, context=None, exc_info=True):
        """记录带有上下文信息的错误"""
        extra = {
            'error_type': error_type
        }
        
        if context:
            extra['context'] = context
        
        self.error(f"{error_type}: {error_message}", extra=extra, exc_info=exc_info)
    
    def set_level(self, level):
        """动态调整日志级别"""
        numeric_level = self.LEVEL_MAP.get(level.lower(), logging.INFO)
        self.logger.setLevel(numeric_level)
        self.info(f"日志级别已调整为: {level.upper()}")
    
    def get_statistics(self):
        """获取日志统计信息"""
        stats = {
            'total_logs': len(self.log_history),
            'level_counts': {},
            'error_count': 0,
            'warning_count': 0,
            'info_count': 0
        }
        
        for entry in self.log_history:
            level = entry['level']
            stats['level_counts'][level] = stats['level_counts'].get(level, 0) + 1
            
            if level == 'ERROR':
                stats['error_count'] += 1
            elif level == 'WARNING':
                stats['warning_count'] += 1
            elif level == 'INFO':
                stats['info_count'] += 1
        
        # 计算错误率
        if stats['total_logs'] > 0:
            stats['error_rate'] = (stats['error_count'] / stats['total_logs']) * 100
        else:
            stats['error_rate'] = 0
        
        return stats
    
    def export_statistics(self, file_path=None):
        """导出日志统计信息"""
        stats = self.get_statistics()
        
        if not file_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(self.log_dir, f"log_statistics_{timestamp}.json")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(stats, f, ensure_ascii=False, indent=2)
            self.info(f"日志统计信息已导出到: {file_path}")
            return file_path
        except Exception as e:
            self.error(f"导出日志统计信息时发生错误: {str(e)}")
            return None
    
    def clear_history(self):
        """清空内存中的日志历史记录"""
        self.log_history.clear()
        self.info("日志历史记录已清空")

# 测试代码
if __name__ == "__main__":
    # 初始化日志管理器
    log_manager = LoggingManager("TestSpider")
    
    # 测试不同级别的日志
    log_manager.debug("这是一条调试日志")
    log_manager.info("这是一条信息日志")
    log_manager.warning("这是一条警告日志")
    log_manager.error("这是一条错误日志")
    
    # 测试请求日志
    log_manager.log_request("https://www.example.com", 200, 123.45)
    log_manager.log_request("https://www.example.com/error", 404, 56.78)
    
    # 测试爬虫进度日志
    log_manager.log_spider_progress("test_spider", 100, 30, 2)
    
    # 测试数据处理日志
    log_manager.log_data_processing("cleaning", 100, 85, 1.23)
    
    # 导出统计信息
    stats_file = log_manager.export_statistics()
    print(f"统计信息已导出到: {stats_file}")
    
    # 保存历史记录
    history_file = log_manager.save_log_history()
    print(f"历史记录已保存到: {history_file}")