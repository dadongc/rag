#!/usr/bin/env python3
"""
RAG订阅系统演示版本
简化版本，可以直接运行演示
"""
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import uuid
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'demo-secret-key'
CORS(app)

# 内存数据库（演示用）
users_db = {}
subscriptions_db = {}
usage_records_db = {}
current_user = None

# 演示RAG数据
demo_rag_data = {
    "前排座椅通风": "前排座椅通风功能位于第116页。该功能可以在炎热天气下为驾驶员和乘客提供舒适的乘坐体验。",
    "儿童安全座椅": "儿童安全座椅固定装置相关内容在第122页。ISOFIX系统位于后排座椅，确保儿童乘车安全。",
    "空调系统": "空调系统的详细说明在第243页。包括温度调节、风量控制和空气循环等功能。",
    "雨刷": "雨刷系统说明在第64页。包括自动雨刷、灵敏度调整等功能。",
    "导航": "导航系统使用说明在第266页。支持语音控制和实时路况显示。"
}

# HTML模板
INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RAG服务订阅系统 - 演示版</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        .demo-badge { position: fixed; top: 10px; right: 10px; z-index: 1000; }
        .usage-progress { height: 8px; }
    </style>
</head>
<body>
    <div class="badge bg-warning demo-badge">演示版本</div>
    
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="#">🤖 RAG智能问答</a>
            <div class="navbar-nav ms-auto">
                <button class="btn btn-outline-light" id="loginBtn">登录/注册</button>
                <span class="navbar-text d-none" id="userInfo">
                    欢迎, <span id="username"></span>
                    <button class="btn btn-sm btn-outline-light ms-2" id="logoutBtn">退出</button>
                </span>
            </div>
        </div>
    </nav>

    <div class="container my-4">
        <div class="row">
            <div class="col-lg-8">
                <!-- 登录区域 -->
                <div class="card" id="loginCard">
                    <div class="card-header">
                        <h5>用户登录</h5>
                    </div>
                    <div class="card-body">
                        <form id="loginForm">
                            <div class="mb-3">
                                <label class="form-label">用户名</label>
                                <input type="text" class="form-control" id="usernameInput" placeholder="输入任意用户名">
                            </div>
                            <button type="submit" class="btn btn-primary">登录/注册</button>
                        </form>
                    </div>
                </div>

                <!-- RAG查询区域 -->
                <div class="card d-none" id="queryCard">
                    <div class="card-header">
                        <h5>🤖 智能问答</h5>
                    </div>
                    <div class="card-body">
                        <div id="noSubscriptionAlert" class="alert alert-warning">
                            ⚠️ 您还没有订阅服务，请先订阅
                            <button class="btn btn-sm btn-warning ms-2" onclick="subscribe()">立即订阅</button>
                        </div>
                        
                        <div id="usageLimitAlert" class="alert alert-danger d-none">
                            ❌ 本月使用次数已达上限，请等待下月重置或续费
                        </div>
                        
                        <div id="querySection" class="d-none">
                            <form id="queryForm">
                                <div class="mb-3">
                                    <label class="form-label">请输入您的问题：</label>
                                    <input type="text" class="form-control" id="queryInput" 
                                           placeholder="例如：前排座椅通风功能在哪里？">
                                    <div class="form-text">
                                        💡 试试这些问题：前排座椅通风、儿童安全座椅、空调系统、雨刷、导航
                                    </div>
                                </div>
                                <button type="submit" class="btn btn-primary">🔍 查询</button>
                            </form>
                            
                            <div id="queryResult" class="mt-4 d-none">
                                <h6>查询结果：</h6>
                                <div class="bg-light p-3 rounded" id="resultContent"></div>
                                <div class="mt-2 text-muted small" id="usageInfo"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="col-lg-4">
                <!-- 订阅状态 -->
                <div class="card">
                    <div class="card-header">
                        <h5>💳 订阅状态</h5>
                    </div>
                    <div class="card-body">
                        <div id="noSubscriptionCard">
                            <div class="text-center">
                                <p class="text-muted">暂无订阅</p>
                                <button class="btn btn-primary" onclick="subscribe()">开始订阅</button>
                            </div>
                        </div>
                        
                        <div id="subscriptionCard" class="d-none">
                            <div class="d-flex justify-content-between mb-2">
                                <span>订阅状态：</span>
                                <span class="badge bg-success">有效</span>
                            </div>
                            <div class="d-flex justify-content-between mb-2">
                                <span>到期时间：</span>
                                <span id="expiresAt"></span>
                            </div>
                            <div class="d-flex justify-content-between mb-2">
                                <span>本月使用：</span>
                                <span id="usageCount">0/50</span>
                            </div>
                            <div class="progress usage-progress mb-3">
                                <div class="progress-bar bg-success" id="usageProgress" style="width: 0%"></div>
                            </div>
                            <div class="d-grid gap-2">
                                <button class="btn btn-outline-primary" onclick="renewSubscription()">续费</button>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- 价格说明 -->
                <div class="card mt-3">
                    <div class="card-header">
                        <h5>💰 服务价格</h5>
                    </div>
                    <div class="card-body text-center">
                        <h3 class="text-primary">¥50<small class="text-muted">/月</small></h3>
                        <ul class="list-unstyled">
                            <li>✅ 每月50次查询</li>
                            <li>✅ 智能RAG问答</li>
                            <li>✅ 24/7技术支持</li>
                            <li>✅ 随时取消</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let currentUser = null;
        let currentSubscription = null;

        // 登录
        document.getElementById('loginForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('usernameInput').value.trim();
            if (!username) return;

            const response = await fetch('/api/demo/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username })
            });

            if (response.ok) {
                const data = await response.json();
                currentUser = data.user;
                currentSubscription = data.subscription;
                updateUI();
                showAlert('登录成功！', 'success');
            }
        });

        // 查询
        document.getElementById('queryForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const query = document.getElementById('queryInput').value.trim();
            if (!query) return;

            const response = await fetch('/api/demo/query', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, username: currentUser.username })
            });

            const data = await response.json();
            if (response.ok) {
                document.getElementById('resultContent').textContent = data.answer;
                document.getElementById('usageInfo').textContent = 
                    `本月已使用 ${data.usage_count}/50 次，剩余 ${50 - data.usage_count} 次`;
                document.getElementById('queryResult').classList.remove('d-none');
                
                // 更新使用情况
                currentSubscription.usage_count = data.usage_count;
                updateSubscriptionUI();
                document.getElementById('queryInput').value = '';
            } else {
                showAlert(data.error, 'danger');
            }
        });

        // 退出登录
        document.getElementById('logoutBtn').addEventListener('click', () => {
            currentUser = null;
            currentSubscription = null;
            updateUI();
            showAlert('已退出登录', 'info');
        });

        function updateUI() {
            const loginCard = document.getElementById('loginCard');
            const queryCard = document.getElementById('queryCard');
            const loginBtn = document.getElementById('loginBtn');
            const userInfo = document.getElementById('userInfo');

            if (currentUser) {
                loginCard.classList.add('d-none');
                queryCard.classList.remove('d-none');
                loginBtn.classList.add('d-none');
                userInfo.classList.remove('d-none');
                document.getElementById('username').textContent = currentUser.username;
                updateSubscriptionUI();
            } else {
                loginCard.classList.remove('d-none');
                queryCard.classList.add('d-none');
                loginBtn.classList.remove('d-none');
                userInfo.classList.add('d-none');
            }
        }

        function updateSubscriptionUI() {
            const noSubCard = document.getElementById('noSubscriptionCard');
            const subCard = document.getElementById('subscriptionCard');
            const noSubAlert = document.getElementById('noSubscriptionAlert');
            const limitAlert = document.getElementById('usageLimitAlert');
            const querySection = document.getElementById('querySection');

            if (currentSubscription && currentSubscription.active) {
                noSubCard.classList.add('d-none');
                subCard.classList.remove('d-none');
                noSubAlert.classList.add('d-none');
                
                const usageCount = currentSubscription.usage_count || 0;
                const remaining = 50 - usageCount;
                
                document.getElementById('expiresAt').textContent = 
                    new Date(currentSubscription.expires_at).toLocaleDateString('zh-CN');
                document.getElementById('usageCount').textContent = `${usageCount}/50`;
                
                const usagePercent = (usageCount / 50) * 100;
                const progressBar = document.getElementById('usageProgress');
                progressBar.style.width = `${usagePercent}%`;
                
                if (remaining > 0) {
                    limitAlert.classList.add('d-none');
                    querySection.classList.remove('d-none');
                } else {
                    limitAlert.classList.remove('d-none');
                    querySection.classList.add('d-none');
                }
            } else {
                noSubCard.classList.remove('d-none');
                subCard.classList.add('d-none');
                noSubAlert.classList.remove('d-none');
                querySection.classList.add('d-none');
            }
        }

        async function subscribe() {
            if (!currentUser) {
                showAlert('请先登录', 'warning');
                return;
            }

            const response = await fetch('/api/demo/subscribe', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: currentUser.username })
            });

            if (response.ok) {
                const data = await response.json();
                currentSubscription = data.subscription;
                updateSubscriptionUI();
                showAlert('订阅成功！现在可以开始使用服务了', 'success');
            }
        }

        async function renewSubscription() {
            const response = await fetch('/api/demo/renew', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: currentUser.username })
            });

            if (response.ok) {
                const data = await response.json();
                currentSubscription = data.subscription;
                updateSubscriptionUI();
                showAlert('续费成功！', 'success');
            }
        }

        function showAlert(message, type) {
            const alertDiv = document.createElement('div');
            alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
            alertDiv.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
            document.querySelector('.container').insertBefore(alertDiv, document.querySelector('.row'));
            setTimeout(() => alertDiv.remove(), 3000);
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(INDEX_TEMPLATE)

@app.route('/api/demo/login', methods=['POST'])
def demo_login():
    """演示登录"""
    data = request.get_json()
    username = data.get('username', '').strip()
    
    if not username:
        return jsonify({'error': '用户名不能为空'}), 400
    
    # 创建或获取用户
    if username not in users_db:
        users_db[username] = {
            'username': username,
            'created_at': datetime.now().isoformat()
        }
    
    user = users_db[username]
    
    # 获取订阅信息
    subscription = subscriptions_db.get(username)
    
    return jsonify({
        'user': user,
        'subscription': subscription
    })

@app.route('/api/demo/subscribe', methods=['POST'])
def demo_subscribe():
    """演示订阅"""
    data = request.get_json()
    username = data.get('username')
    
    if username not in users_db:
        return jsonify({'error': '用户不存在'}), 404
    
    # 创建订阅
    expires_at = datetime.now() + timedelta(days=30)
    subscription = {
        'active': True,
        'expires_at': expires_at.isoformat(),
        'usage_count': 0,
        'monthly_limit': 50,
        'price': 50.0
    }
    
    subscriptions_db[username] = subscription
    
    return jsonify({
        'message': '订阅成功',
        'subscription': subscription
    })

@app.route('/api/demo/renew', methods=['POST'])
def demo_renew():
    """演示续费"""
    data = request.get_json()
    username = data.get('username')
    
    if username not in subscriptions_db:
        return jsonify({'error': '没有找到订阅'}), 404
    
    # 续费一个月
    subscription = subscriptions_db[username]
    current_expires = datetime.fromisoformat(subscription['expires_at'])
    
    if current_expires > datetime.now():
        new_expires = current_expires + timedelta(days=30)
    else:
        new_expires = datetime.now() + timedelta(days=30)
    
    subscription['expires_at'] = new_expires.isoformat()
    subscription['active'] = True
    
    return jsonify({
        'message': '续费成功',
        'subscription': subscription
    })

@app.route('/api/demo/query', methods=['POST'])
def demo_query():
    """演示RAG查询"""
    data = request.get_json()
    username = data.get('username')
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': '查询内容不能为空'}), 400
    
    # 检查订阅
    subscription = subscriptions_db.get(username)
    if not subscription or not subscription['active']:
        return jsonify({'error': '没有有效订阅'}), 403
    
    # 检查使用次数
    if subscription['usage_count'] >= subscription['monthly_limit']:
        return jsonify({'error': '本月使用次数已达上限'}), 403
    
    # 简单的关键词匹配
    answer = "抱歉，我无法在文档中找到相关信息。请尝试重新表述您的问题。"
    
    for keyword, response in demo_rag_data.items():
        if keyword in query:
            answer = response
            break
    
    # 增加使用次数
    subscription['usage_count'] += 1
    
    # 记录使用
    if username not in usage_records_db:
        usage_records_db[username] = []
    
    usage_records_db[username].append({
        'query': query,
        'answer': answer,
        'timestamp': datetime.now().isoformat()
    })
    
    return jsonify({
        'query': query,
        'answer': answer,
        'usage_count': subscription['usage_count']
    })

if __name__ == '__main__':
    print("🚀 启动RAG订阅系统演示版")
    print("📱 访问地址: http://localhost:5000")
    print("💡 这是一个演示版本，数据保存在内存中")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)