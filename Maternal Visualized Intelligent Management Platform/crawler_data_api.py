from flask import Blueprint, request, jsonify
import json
import os
import logging
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd
import numpy as np

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('CrawlerDataAPI')

# 创建蓝图
crawler_data_api = Blueprint('crawler_data_api', __name__)

# 数据库配置
DATABASE_CONFIG = {
    'user': 'admin',
    'password': 'password',
    'host': 'localhost',
    'port': 3306,
    'database': 'maternal_health_db'
}

# 创建数据库引擎
engine = create_engine(
    f"mysql+pymysql://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@"
    f"{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"
)

# 数据存储路径
DATA_STORAGE_PATH = os.path.join('data', 'crawler_results')
os.makedirs(DATA_STORAGE_PATH, exist_ok=True)

@crawler_data_api.route('/api/crawler/health-check', methods=['GET'])
def health_check():
    """健康检查接口"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'Crawler Data API'
    })

@crawler_data_api.route('/api/crawler/data', methods=['POST'])
def save_crawler_data():
    """保存爬虫数据的API端点"""
    try:
        # 获取请求数据
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # 验证必要字段
        if 'source' not in data or 'records' not in data:
            return jsonify({'error': 'Missing required fields: source, records'}), 400
        
        source = data['source']
        records = data['records']
        
        if not isinstance(records, list):
            return jsonify({'error': 'records must be a list'}), 400
        
        # 生成时间戳和文件名
        timestamp = datetime.now()
        timestamp_str = timestamp.strftime('%Y%m%d_%H%M%S')
        filename = f"crawler_data_{source}_{timestamp_str}.json"
        file_path = os.path.join(DATA_STORAGE_PATH, filename)
        
        # 保存原始数据到文件
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"保存了{len(records)}条来自{source}的爬虫数据到{file_path}")
        
        # 尝试将数据存储到数据库
        try:
            store_to_database(source, records, timestamp)
        except Exception as db_error:
            logger.error(f"数据库存储失败: {str(db_error)}")
            # 数据库存储失败不影响API响应，返回文件存储成功
            return jsonify({
                'status': 'partial_success',
                'message': f'Saved {len(records)} records to file, database storage failed',
                'file_path': file_path,
                'record_count': len(records)
            }), 207
        
        return jsonify({
            'status': 'success',
            'message': f'Successfully saved {len(records)} records from {source}',
            'file_path': file_path,
            'record_count': len(records)
        }), 200
        
    except json.JSONDecodeError:
        return jsonify({'error': 'Invalid JSON format'}), 400
    except Exception as e:
        logger.error(f"处理爬虫数据时发生错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

def store_to_database(source, records, timestamp):
    """将爬虫数据存储到数据库"""
    # 创建数据表（如果不存在）
    with engine.connect() as conn:
        # 创建爬虫数据临时表
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS crawler_data (
            id INT AUTO_INCREMENT PRIMARY KEY,
            source VARCHAR(100) NOT NULL,
            title VARCHAR(255),
            content TEXT,
            url VARCHAR(500),
            published_date DATE,
            keywords TEXT,
            data_quality INT,
            retrieved_at DATETIME,
            raw_data JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_source (source),
            INDEX idx_retrieved_at (retrieved_at)
        )
        """))
        conn.commit()
        
        # 准备插入数据
        for record in records:
            # 提取字段，处理可能缺失的值
            title = record.get('title', '')[:255] if record.get('title') else None
            content = record.get('content', '')
            url = record.get('url', '')[:500] if record.get('url') else None
            
            # 处理发布日期
            published_date = None
            if record.get('published_date'):
                try:
                    if isinstance(record['published_date'], str):
                        published_date = datetime.strptime(record['published_date'], '%Y-%m-%d')
                    else:
                        published_date = record['published_date']
                except ValueError:
                    published_date = None
            
            keywords = json.dumps(record.get('keywords', [])) if isinstance(record.get('keywords'), list) else None
            data_quality = record.get('data_quality', 0)
            
            # 存储原始数据
            raw_data = json.dumps(record, ensure_ascii=False)
            
            # 插入数据
            try:
                conn.execute(text("""
                INSERT INTO crawler_data 
                (source, title, content, url, published_date, keywords, data_quality, retrieved_at, raw_data)
                VALUES (:source, :title, :content, :url, :published_date, :keywords, :data_quality, :retrieved_at, :raw_data)
                """), {
                    'source': source,
                    'title': title,
                    'content': content,
                    'url': url,
                    'published_date': published_date,
                    'keywords': keywords,
                    'data_quality': data_quality,
                    'retrieved_at': timestamp,
                    'raw_data': raw_data
                })
            except SQLAlchemyError as e:
                logger.warning(f"插入单条记录失败: {str(e)}, 记录: {title}")
                # 继续处理其他记录
                continue
        
        conn.commit()

@crawler_data_api.route('/api/crawler/data', methods=['GET'])
def get_crawler_data():
    """获取爬虫数据的API端点"""
    try:
        # 获取查询参数
        source = request.args.get('source')
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        
        # 构建查询
        query = "SELECT * FROM crawler_data WHERE 1=1"
        params = {}
        
        if source:
            query += " AND source = :source"
            params['source'] = source
        
        query += " ORDER BY retrieved_at DESC LIMIT :limit OFFSET :offset"
        params['limit'] = limit
        params['offset'] = offset
        
        # 执行查询
        with engine.connect() as conn:
            result = conn.execute(text(query), params)
            columns = result.keys()
            data = [dict(zip(columns, row)) for row in result]
            
            # 处理JSON字段
            for item in data:
                if item.get('keywords'):
                    try:
                        item['keywords'] = json.loads(item['keywords'])
                    except:
                        pass
                if item.get('raw_data'):
                    try:
                        item['raw_data'] = json.loads(item['raw_data'])
                    except:
                        pass
            
            # 获取总数
            count_query = "SELECT COUNT(*) as count FROM crawler_data WHERE 1=1"
            count_params = {} if not source else {'source': source}
            if source:
                count_query += " AND source = :source"
            
            count_result = conn.execute(text(count_query), count_params)
            total = count_result.scalar()
        
        return jsonify({
            'data': data,
            'total': total,
            'limit': limit,
            'offset': offset
        })
        
    except Exception as e:
        logger.error(f"获取爬虫数据时发生错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

@crawler_data_api.route('/api/crawler/stats', methods=['GET'])
def get_crawler_stats():
    """获取爬虫数据统计信息"""
    try:
        with engine.connect() as conn:
            # 获取各来源数据统计
            source_stats_query = """
            SELECT source, COUNT(*) as count,
                   MIN(retrieved_at) as first_retrieved,
                   MAX(retrieved_at) as last_retrieved
            FROM crawler_data
            GROUP BY source
            ORDER BY count DESC
            """
            source_stats = conn.execute(text(source_stats_query)).fetchall()
            
            # 获取质量分布
            quality_stats_query = """
            SELECT data_quality, COUNT(*) as count
            FROM crawler_data
            GROUP BY data_quality
            ORDER BY data_quality DESC
            """
            quality_stats = conn.execute(text(quality_stats_query)).fetchall()
            
            # 获取总体统计
            total_query = "SELECT COUNT(*) as total FROM crawler_data"
            total = conn.execute(text(total_query)).scalar()
            
            return jsonify({
                'total_records': total,
                'source_statistics': [{
                    'source': stat[0],
                    'count': stat[1],
                    'first_retrieved': stat[2].isoformat() if stat[2] else None,
                    'last_retrieved': stat[3].isoformat() if stat[3] else None
                } for stat in source_stats],
                'quality_statistics': [{
                    'quality_score': stat[0],
                    'count': stat[1]
                } for stat in quality_stats]
            })
            
    except Exception as e:
        logger.error(f"获取爬虫统计信息时发生错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

@crawler_data_api.route('/api/crawler/data/<int:data_id>', methods=['DELETE'])
def delete_crawler_data(data_id):
    """删除指定的爬虫数据记录"""
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text("DELETE FROM crawler_data WHERE id = :id"),
                {'id': data_id}
            )
            conn.commit()
            
            if result.rowcount == 0:
                return jsonify({'error': 'Record not found'}), 404
            
            return jsonify({
                'status': 'success',
                'message': f'Record {data_id} deleted successfully'
            })
            
    except Exception as e:
        logger.error(f"删除爬虫数据时发生错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 批量数据导入功能
@crawler_data_api.route('/api/crawler/import', methods=['POST'])
def import_crawler_data():
    """从文件导入爬虫数据"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.json'):
            return jsonify({'error': 'Only JSON files are supported'}), 400
        
        # 读取文件内容
        file_content = file.read().decode('utf-8')
        data = json.loads(file_content)
        
        # 验证数据格式
        if 'source' not in data or 'records' not in data:
            return jsonify({'error': 'Invalid file format: missing source or records'}), 400
        
        # 保存到数据库
        timestamp = datetime.now()
        store_to_database(data['source'], data['records'], timestamp)
        
        # 保存到数据目录
        filename = f"imported_{data['source']}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(DATA_STORAGE_PATH, filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            'status': 'success',
            'message': f'Successfully imported {len(data["records"])} records from {data["source"]}',
            'record_count': len(data['records'])
        })
        
    except json.JSONDecodeError:
        return jsonify({'error': 'Invalid JSON format in file'}), 400
    except Exception as e:
        logger.error(f"导入爬虫数据时发生错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

def register_crawler_api(app):
    """注册爬虫数据API蓝图"""
    app.register_blueprint(crawler_data_api)
    logger.info("爬虫数据API已注册")
