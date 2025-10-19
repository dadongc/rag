#!/usr/bin/env python3
"""
RAG订阅系统启动脚本
"""
import os
from flask_migrate import upgrade
from app import app, db

def create_tables():
    """创建数据库表"""
    with app.app_context():
        db.create_all()
        print("数据库表创建完成")

def init_db():
    """初始化数据库"""
    if not os.path.exists('migrations'):
        from flask_migrate import init
        with app.app_context():
            init()
            print("数据库迁移初始化完成")
    
    with app.app_context():
        try:
            upgrade()
            print("数据库迁移完成")
        except:
            create_tables()

if __name__ == '__main__':
    # 检查环境变量文件
    if os.path.exists('.env'):
        from dotenv import load_dotenv
        load_dotenv()
        print("已加载环境变量文件")
    
    # 初始化数据库
    init_db()
    
    # 启动应用
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    print(f"启动RAG订阅系统...")
    print(f"访问地址: http://localhost:{port}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)