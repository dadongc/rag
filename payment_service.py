from alipay import AliPay
import requests
import json
import uuid
from datetime import datetime
from config import Config

class PaymentService:
    """支付服务类"""
    
    def __init__(self):
        self.config = Config()
        self._init_alipay()
    
    def _init_alipay(self):
        """初始化支付宝"""
        try:
            # 读取密钥文件
            with open(self.config.ALIPAY_PRIVATE_KEY_PATH, 'r') as f:
                app_private_key = f.read()
            
            with open(self.config.ALIPAY_PUBLIC_KEY_PATH, 'r') as f:
                alipay_public_key = f.read()
            
            self.alipay = AliPay(
                appid=self.config.ALIPAY_APP_ID,
                app_notify_url=None,
                app_private_key_string=app_private_key,
                alipay_public_key_string=alipay_public_key,
                sign_type="RSA2",
                debug=self.config.ALIPAY_SANDBOX
            )
        except Exception as e:
            print(f"支付宝初始化失败: {e}")
            self.alipay = None
    
    def create_alipay_order(self, order_id, amount, subject, return_url=None, notify_url=None):
        """创建支付宝订单"""
        if not self.alipay:
            return None, "支付宝未正确配置"
        
        try:
            order_string = self.alipay.api_alipay_trade_page_pay(
                out_trade_no=order_id,
                total_amount=str(amount),
                subject=subject,
                return_url=return_url,
                notify_url=notify_url
            )
            return order_string, None
        except Exception as e:
            return None, str(e)
    
    def verify_alipay_callback(self, data):
        """验证支付宝回调"""
        if not self.alipay:
            return False
        
        try:
            signature = data.pop("sign")
            success = self.alipay.verify(data, signature)
            return success
        except Exception as e:
            print(f"支付宝回调验证失败: {e}")
            return False
    
    def create_wechat_order(self, order_id, amount, description, user_ip):
        """创建微信支付订单"""
        # 微信支付实现（需要根据实际情况配置）
        url = "https://api.mch.weixin.qq.com/v3/pay/transactions/native"
        
        data = {
            "appid": self.config.WECHAT_APP_ID,
            "mchid": self.config.WECHAT_MCH_ID,
            "description": description,
            "out_trade_no": order_id,
            "amount": {
                "total": int(amount * 100),  # 微信支付金额以分为单位
                "currency": "CNY"
            },
            "notify_url": "https://your-domain.com/api/payment/wechat/callback"
        }
        
        try:
            # 这里需要实现微信支付的签名和请求
            # 具体实现需要根据微信支付SDK
            response = requests.post(url, json=data)
            return response.json(), None
        except Exception as e:
            return None, str(e)

class SubscriptionService:
    """订阅服务类"""
    
    @staticmethod
    def create_subscription(user_id, plan_type='monthly'):
        """创建订阅"""
        from models import Subscription, db
        from datetime import datetime, timedelta
        
        # 检查是否已有有效订阅
        existing = Subscription.query.filter_by(
            user_id=user_id, 
            status='active'
        ).filter(
            Subscription.expires_at > datetime.utcnow()
        ).first()
        
        if existing:
            return existing, "用户已有有效订阅"
        
        # 创建新订阅
        subscription = Subscription(
            user_id=user_id,
            plan_type=plan_type,
            status='pending',
            monthly_limit=Config.MONTHLY_USAGE_LIMIT,
            price=Config.MONTHLY_PRICE,
            starts_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(days=30)
        )
        
        db.session.add(subscription)
        db.session.commit()
        
        return subscription, None
    
    @staticmethod
    def renew_subscription(subscription_id):
        """续费订阅"""
        from models import Subscription, db
        
        subscription = Subscription.query.get(subscription_id)
        if not subscription:
            return None, "订阅不存在"
        
        subscription.renew()
        db.session.commit()
        
        return subscription, None
    
    @staticmethod
    def cancel_subscription(subscription_id):
        """取消订阅"""
        from models import Subscription, db
        
        subscription = Subscription.query.get(subscription_id)
        if not subscription:
            return None, "订阅不存在"
        
        subscription.status = 'cancelled'
        subscription.updated_at = datetime.utcnow()
        db.session.commit()
        
        return subscription, None