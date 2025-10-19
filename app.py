from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
from flask_migrate import Migrate
from datetime import datetime, timedelta
import bcrypt

from config import Config
from models import db, User, Subscription, Payment, UsageRecord
from payment_service import PaymentService, SubscriptionService

app = Flask(__name__)
app.config.from_object(Config)

# 初始化扩展
db.init_app(app)
migrate = Migrate(app, db)
jwt = JWTManager(app)
CORS(app)

# 初始化支付服务
payment_service = PaymentService()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('email') or not data.get('password'):
        return jsonify({'error': '缺少必要字段'}), 400
    
    # 检查用户是否已存在
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': '邮箱已存在'}), 400
    
    # 创建新用户
    user = User(
        username=data['username'],
        email=data['email']
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    # 生成访问令牌
    access_token = create_access_token(identity=user.id)
    
    return jsonify({
        'message': '注册成功',
        'access_token': access_token,
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email
        }
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': '缺少用户名或密码'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'error': '用户名或密码错误'}), 401
    
    access_token = create_access_token(identity=user.id)
    
    return jsonify({
        'message': '登录成功',
        'access_token': access_token,
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email
        }
    }), 200

@app.route('/api/user/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    """获取用户信息"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    subscription = user.current_subscription
    
    return jsonify({
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'created_at': user.created_at.isoformat()
        },
        'subscription': {
            'active': subscription is not None,
            'expires_at': subscription.expires_at.isoformat() if subscription else None,
            'monthly_limit': subscription.monthly_limit if subscription else 0,
            'usage_count': user.monthly_usage_count,
            'remaining': (subscription.monthly_limit - user.monthly_usage_count) if subscription else 0
        }
    }), 200

@app.route('/api/subscription/create', methods=['POST'])
@jwt_required()
def create_subscription():
    """创建订阅"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    plan_type = data.get('plan_type', 'monthly')
    
    subscription, error = SubscriptionService.create_subscription(user_id, plan_type)
    
    if error:
        return jsonify({'error': error}), 400
    
    return jsonify({
        'message': '订阅创建成功',
        'subscription': {
            'id': subscription.id,
            'plan_type': subscription.plan_type,
            'price': subscription.price,
            'starts_at': subscription.starts_at.isoformat(),
            'expires_at': subscription.expires_at.isoformat(),
            'status': subscription.status
        }
    }), 201

@app.route('/api/payment/create', methods=['POST'])
@jwt_required()
def create_payment():
    """创建支付订单"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    subscription_id = data.get('subscription_id')
    payment_method = data.get('payment_method', 'alipay')  # alipay, wechat
    
    subscription = Subscription.query.get(subscription_id)
    if not subscription or subscription.user_id != user_id:
        return jsonify({'error': '订阅不存在'}), 404
    
    # 创建支付记录
    payment = Payment(
        subscription_id=subscription_id,
        payment_method=payment_method,
        amount=subscription.price,
        status='pending'
    )
    db.session.add(payment)
    db.session.commit()
    
    # 根据支付方式创建订单
    if payment_method == 'alipay':
        order_string, error = payment_service.create_alipay_order(
            order_id=payment.payment_id,
            amount=subscription.price,
            subject=f"RAG服务订阅 - {subscription.plan_type}",
            return_url=f"{request.host_url}payment/success",
            notify_url=f"{request.host_url}api/payment/alipay/callback"
        )
        
        if error:
            return jsonify({'error': error}), 500
        
        return jsonify({
            'payment_id': payment.payment_id,
            'payment_url': f"https://openapi.alipay.com/gateway.do?{order_string}"
        }), 200
    
    elif payment_method == 'wechat':
        order_data, error = payment_service.create_wechat_order(
            order_id=payment.payment_id,
            amount=subscription.price,
            description=f"RAG服务订阅 - {subscription.plan_type}",
            user_ip=request.remote_addr
        )
        
        if error:
            return jsonify({'error': error}), 500
        
        return jsonify({
            'payment_id': payment.payment_id,
            'qr_code': order_data.get('code_url')
        }), 200
    
    return jsonify({'error': '不支持的支付方式'}), 400

@app.route('/api/payment/alipay/callback', methods=['POST'])
def alipay_callback():
    """支付宝支付回调"""
    data = request.form.to_dict()
    
    # 验证签名
    if not payment_service.verify_alipay_callback(data.copy()):
        return 'fail'
    
    # 处理支付结果
    out_trade_no = data.get('out_trade_no')
    trade_status = data.get('trade_status')
    
    payment = Payment.query.filter_by(payment_id=out_trade_no).first()
    if not payment:
        return 'fail'
    
    if trade_status == 'TRADE_SUCCESS':
        payment.status = 'success'
        payment.trade_no = data.get('trade_no')
        
        # 激活订阅
        subscription = payment.subscription
        subscription.status = 'active'
        subscription.updated_at = datetime.utcnow()
        
        db.session.commit()
    
    return 'success'

@app.route('/api/rag/query', methods=['POST'])
@jwt_required()
def rag_query():
    """RAG查询接口（需要订阅）"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    # 检查用户是否可以使用服务
    can_use, message = user.can_use_service()
    if not can_use:
        return jsonify({'error': message}), 403
    
    data = request.get_json()
    query = data.get('query', '')
    
    if not query:
        return jsonify({'error': '查询内容不能为空'}), 400
    
    # 这里实现你的RAG逻辑
    # 示例响应
    response = f"基于RAG系统的回答：{query}"
    
    # 记录使用
    UsageRecord.record_usage(
        user_id=user_id,
        service_type='rag_query',
        query_text=query,
        response_length=len(response)
    )
    
    return jsonify({
        'query': query,
        'response': response,
        'usage_info': {
            'monthly_usage': user.monthly_usage_count + 1,
            'monthly_limit': user.current_subscription.monthly_limit,
            'remaining': user.current_subscription.monthly_limit - user.monthly_usage_count - 1
        }
    }), 200

@app.route('/api/subscription/renew', methods=['POST'])
@jwt_required()
def renew_subscription():
    """续费订阅"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    subscription_id = data.get('subscription_id')
    
    subscription = Subscription.query.get(subscription_id)
    if not subscription or subscription.user_id != user_id:
        return jsonify({'error': '订阅不存在'}), 404
    
    subscription, error = SubscriptionService.renew_subscription(subscription_id)
    
    if error:
        return jsonify({'error': error}), 400
    
    return jsonify({
        'message': '续费成功',
        'subscription': {
            'id': subscription.id,
            'expires_at': subscription.expires_at.isoformat(),
            'status': subscription.status
        }
    }), 200

@app.route('/payment/success')
def payment_success():
    """支付成功页面"""
    return render_template('payment_success.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)