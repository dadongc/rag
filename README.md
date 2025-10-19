# RAG服务订阅系统

这是一个基于Flask的RAG（检索增强生成）服务订阅系统，支持月付费模式，每月50元，提供50次查询服务。

## 功能特性

- 🔐 **用户认证系统** - 注册、登录、JWT认证
- 💳 **订阅管理** - 月付费订阅，自动续费
- 💰 **支付集成** - 支持支付宝和微信支付
- 📊 **使用统计** - 实时跟踪查询次数和限制
- 🤖 **RAG服务** - 智能问答系统
- 📱 **响应式界面** - 现代化Web界面

## 系统架构

```
RAG订阅系统/
├── app.py              # Flask主应用
├── models.py           # 数据库模型
├── config.py           # 配置文件
├── payment_service.py  # 支付服务
├── run.py             # 启动脚本
├── requirements.txt    # 依赖包
├── templates/         # HTML模板
├── static/           # 静态资源
└── keys/             # 支付密钥文件
```

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <your-repo-url>
cd rag-subscription-system

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\\Scripts\\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，填入你的配置
nano .env
```

### 3. 配置支付

#### 支付宝配置

1. 在[支付宝开放平台](https://open.alipay.com/)创建应用
2. 获取应用ID、私钥和公钥
3. 将密钥文件放在`keys/`目录下：
   - `keys/alipay_private_key.pem` - 应用私钥
   - `keys/alipay_public_key.pem` - 支付宝公钥

#### 微信支付配置

1. 在[微信支付商户平台](https://pay.weixin.qq.com/)申请商户号
2. 获取应用ID、商户号、API密钥
3. 下载证书文件到`keys/`目录：
   - `keys/wechat_cert.pem` - 商户证书
   - `keys/wechat_key.pem` - 商户私钥

### 4. 启动系统

```bash
# 开发模式启动
python run.py

# 生产模式启动
FLASK_ENV=production python run.py
```

访问 http://localhost:5000 查看系统。

## 数据库模型

### User（用户表）
- id: 用户ID
- username: 用户名
- email: 邮箱
- password_hash: 密码哈希
- created_at: 创建时间

### Subscription（订阅表）
- id: 订阅ID
- user_id: 用户ID
- plan_type: 订阅类型（monthly）
- status: 状态（pending/active/expired/cancelled）
- monthly_limit: 月度限制次数
- price: 价格
- starts_at: 开始时间
- expires_at: 过期时间

### Payment（支付记录表）
- id: 支付ID
- subscription_id: 订阅ID
- payment_id: 支付订单号
- payment_method: 支付方式（alipay/wechat）
- amount: 金额
- status: 状态（pending/success/failed）
- trade_no: 交易号

### UsageRecord（使用记录表）
- id: 记录ID
- user_id: 用户ID
- service_type: 服务类型
- query_text: 查询内容
- response_length: 响应长度
- created_at: 创建时间

## API接口

### 认证接口
- `POST /api/register` - 用户注册
- `POST /api/login` - 用户登录
- `GET /api/user/profile` - 获取用户信息

### 订阅接口
- `POST /api/subscription/create` - 创建订阅
- `POST /api/subscription/renew` - 续费订阅
- `POST /api/subscription/{id}/cancel` - 取消订阅

### 支付接口
- `POST /api/payment/create` - 创建支付订单
- `POST /api/payment/alipay/callback` - 支付宝回调
- `POST /api/payment/wechat/callback` - 微信支付回调

### 服务接口
- `POST /api/rag/query` - RAG查询（需要订阅）

## 订阅规则

- **价格**: 50元/月
- **使用限制**: 每月50次查询
- **计费周期**: 按自然月计算
- **续费**: 支持自动续费和手动续费
- **取消**: 随时可以取消，已付费时间仍有效

## 部署建议

### 生产环境部署

1. **使用PostgreSQL数据库**
```bash
# 安装PostgreSQL
pip install psycopg2-binary

# 修改DATABASE_URL
DATABASE_URL=postgresql://username:password@localhost/dbname
```

2. **使用Gunicorn部署**
```bash
# 安装Gunicorn
pip install gunicorn

# 启动服务
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

3. **使用Nginx反向代理**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

4. **使用Redis缓存**
```bash
# 安装Redis相关包
pip install redis flask-caching

# 配置缓存
CACHE_TYPE=redis
CACHE_REDIS_URL=redis://localhost:6379/0
```

### Docker部署

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["python", "run.py"]
```

## 监控和日志

建议添加以下监控：

1. **应用性能监控** - 使用APM工具
2. **支付状态监控** - 监控支付成功率
3. **用户使用统计** - 分析用户行为
4. **系统资源监控** - CPU、内存、磁盘使用

## 安全建议

1. **HTTPS部署** - 生产环境必须使用HTTPS
2. **密钥管理** - 使用环境变量管理敏感信息
3. **输入验证** - 对所有用户输入进行验证
4. **访问控制** - 实现适当的权限控制
5. **日志审计** - 记录关键操作日志

## 扩展功能

可以考虑添加的功能：

- 📈 **数据分析面板** - 用户使用统计
- 🎯 **多种订阅计划** - 不同价格和限制
- 🔔 **通知系统** - 邮件和短信通知
- 👥 **团队订阅** - 企业用户支持
- 🌍 **国际化** - 多语言支持
- 📱 **移动应用** - React Native或Flutter

## 技术支持

如有问题，请：

1. 查看日志文件
2. 检查配置是否正确
3. 确认支付配置是否有效
4. 联系技术支持

## 许可证

MIT License