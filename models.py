from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import uuid

db = SQLAlchemy()

class User(db.Model):
    """用户模型"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联关系
    subscriptions = db.relationship('Subscription', backref='user', lazy=True)
    usage_records = db.relationship('UsageRecord', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    @property
    def current_subscription(self):
        """获取当前有效订阅"""
        return Subscription.query.filter_by(
            user_id=self.id, 
            status='active'
        ).filter(
            Subscription.expires_at > datetime.utcnow()
        ).first()
    
    @property
    def monthly_usage_count(self):
        """获取本月使用次数"""
        now = datetime.utcnow()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return UsageRecord.query.filter_by(user_id=self.id).filter(
            UsageRecord.created_at >= month_start
        ).count()
    
    def can_use_service(self):
        """检查用户是否可以使用服务"""
        subscription = self.current_subscription
        if not subscription:
            return False, "没有有效订阅"
        
        if self.monthly_usage_count >= subscription.monthly_limit:
            return False, "本月使用次数已达上限"
        
        return True, "可以使用"

class Subscription(db.Model):
    """订阅模型"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    plan_type = db.Column(db.String(50), default='monthly')  # monthly, yearly
    status = db.Column(db.String(20), default='pending')  # pending, active, expired, cancelled
    monthly_limit = db.Column(db.Integer, default=50)  # 每月使用次数限制
    price = db.Column(db.Float, nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系
    payments = db.relationship('Payment', backref='subscription', lazy=True)
    
    def is_active(self):
        """检查订阅是否有效"""
        return (self.status == 'active' and 
                self.starts_at <= datetime.utcnow() <= self.expires_at)
    
    def renew(self, months=1):
        """续费订阅"""
        if self.expires_at > datetime.utcnow():
            # 如果还没过期，从过期时间开始续费
            self.expires_at += timedelta(days=30 * months)
        else:
            # 如果已过期，从现在开始续费
            self.starts_at = datetime.utcnow()
            self.expires_at = datetime.utcnow() + timedelta(days=30 * months)
        
        self.status = 'active'
        self.updated_at = datetime.utcnow()

class Payment(db.Model):
    """支付记录模型"""
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscription.id'), nullable=False)
    payment_id = db.Column(db.String(100), unique=True, nullable=False)  # 第三方支付ID
    payment_method = db.Column(db.String(20), nullable=False)  # alipay, wechat
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, success, failed, refunded
    trade_no = db.Column(db.String(100))  # 交易号
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.payment_id:
            self.payment_id = str(uuid.uuid4())

class UsageRecord(db.Model):
    """使用记录模型"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    service_type = db.Column(db.String(50), default='rag_query')  # 服务类型
    query_text = db.Column(db.Text)  # 查询内容（可选）
    response_length = db.Column(db.Integer)  # 响应长度（可选）
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def record_usage(user_id, service_type='rag_query', query_text=None, response_length=None):
        """记录使用"""
        usage = UsageRecord(
            user_id=user_id,
            service_type=service_type,
            query_text=query_text,
            response_length=response_length
        )
        db.session.add(usage)
        db.session.commit()
        return usage