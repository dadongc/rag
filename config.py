import os
from datetime import timedelta

class Config:
    # 基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///subscription.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT配置
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-string'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # 订阅配置
    MONTHLY_PRICE = 50.00  # 50元/月
    MONTHLY_USAGE_LIMIT = 50  # 50次/月
    
    # 支付宝配置
    ALIPAY_APP_ID = os.environ.get('ALIPAY_APP_ID') or ''
    ALIPAY_PRIVATE_KEY_PATH = os.environ.get('ALIPAY_PRIVATE_KEY_PATH') or ''
    ALIPAY_PUBLIC_KEY_PATH = os.environ.get('ALIPAY_PUBLIC_KEY_PATH') or ''
    ALIPAY_SANDBOX = os.environ.get('ALIPAY_SANDBOX', 'True').lower() == 'true'
    
    # 微信支付配置
    WECHAT_APP_ID = os.environ.get('WECHAT_APP_ID') or ''
    WECHAT_MCH_ID = os.environ.get('WECHAT_MCH_ID') or ''
    WECHAT_API_KEY = os.environ.get('WECHAT_API_KEY') or ''
    WECHAT_CERT_PATH = os.environ.get('WECHAT_CERT_PATH') or ''
    WECHAT_KEY_PATH = os.environ.get('WECHAT_KEY_PATH') or ''