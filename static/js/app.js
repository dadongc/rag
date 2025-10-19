// 应用主要JavaScript文件
class App {
    constructor() {
        this.token = localStorage.getItem('access_token');
        this.user = null;
        this.subscription = null;
        
        this.init();
    }
    
    init() {
        this.bindEvents();
        this.checkAuth();
    }
    
    bindEvents() {
        // 登录按钮
        document.getElementById('loginBtn').addEventListener('click', (e) => {
            e.preventDefault();
            this.showLoginModal();
        });
        
        // 注册按钮
        document.getElementById('registerBtn').addEventListener('click', (e) => {
            e.preventDefault();
            this.showRegisterModal();
        });
        
        // 登出按钮
        document.getElementById('logoutBtn').addEventListener('click', (e) => {
            e.preventDefault();
            this.logout();
        });
        
        // 登录表单
        document.getElementById('loginForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.login();
        });
        
        // 注册表单
        document.getElementById('registerForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.register();
        });
        
        // 查询表单
        document.getElementById('queryForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.performQuery();
        });
    }
    
    async checkAuth() {
        if (this.token) {
            try {
                const response = await fetch('/api/user/profile', {
                    headers: {
                        'Authorization': `Bearer ${this.token}`,
                        'Content-Type': 'application/json'
                    }
                });
                
                if (response.ok) {
                    const data = await response.json();
                    this.user = data.user;
                    this.subscription = data.subscription;
                    this.updateUI();
                } else {
                    this.logout();
                }
            } catch (error) {
                console.error('认证检查失败:', error);
                this.logout();
            }
        } else {
            this.updateUI();
        }
    }
    
    updateUI() {
        const loginBtn = document.getElementById('loginBtn');
        const registerBtn = document.getElementById('registerBtn');
        const userMenu = document.getElementById('userMenu');
        const username = document.getElementById('username');
        
        if (this.user) {
            // 已登录状态
            loginBtn.classList.add('d-none');
            registerBtn.classList.add('d-none');
            userMenu.classList.remove('d-none');
            username.textContent = this.user.username;
            
            this.updateSubscriptionUI();
            this.updateQueryUI();
        } else {
            // 未登录状态
            loginBtn.classList.remove('d-none');
            registerBtn.classList.remove('d-none');
            userMenu.classList.add('d-none');
            
            document.getElementById('loginRequired').classList.remove('d-none');
            document.getElementById('querySection').classList.add('d-none');
            document.getElementById('noSubscription').classList.remove('d-none');
            document.getElementById('subscriptionInfo').classList.add('d-none');
        }
    }
    
    updateSubscriptionUI() {
        const noSubscription = document.getElementById('noSubscription');
        const subscriptionInfo = document.getElementById('subscriptionInfo');
        
        if (this.subscription && this.subscription.active) {
            noSubscription.classList.add('d-none');
            subscriptionInfo.classList.remove('d-none');
            
            // 更新订阅信息
            document.getElementById('expiresAt').textContent = 
                new Date(this.subscription.expires_at).toLocaleDateString('zh-CN');
            
            const usageText = `${this.subscription.usage_count}/${this.subscription.monthly_limit}`;
            document.getElementById('usageCount').textContent = usageText;
            
            const usagePercent = (this.subscription.usage_count / this.subscription.monthly_limit) * 100;
            const progressBar = document.getElementById('usageProgress');
            progressBar.style.width = `${usagePercent}%`;
            progressBar.setAttribute('aria-valuenow', usagePercent);
            
            // 根据使用情况设置进度条颜色
            progressBar.className = 'progress-bar';
            if (usagePercent >= 90) {
                progressBar.classList.add('bg-danger');
            } else if (usagePercent >= 70) {
                progressBar.classList.add('bg-warning');
            } else {
                progressBar.classList.add('bg-success');
            }
        } else {
            noSubscription.classList.remove('d-none');
            subscriptionInfo.classList.add('d-none');
        }
    }
    
    updateQueryUI() {
        const loginRequired = document.getElementById('loginRequired');
        const subscriptionRequired = document.getElementById('subscriptionRequired');
        const usageLimitReached = document.getElementById('usageLimitReached');
        const querySection = document.getElementById('querySection');
        
        loginRequired.classList.add('d-none');
        
        if (!this.subscription || !this.subscription.active) {
            subscriptionRequired.classList.remove('d-none');
            usageLimitReached.classList.add('d-none');
            querySection.classList.add('d-none');
        } else if (this.subscription.remaining <= 0) {
            subscriptionRequired.classList.add('d-none');
            usageLimitReached.classList.remove('d-none');
            querySection.classList.add('d-none');
        } else {
            subscriptionRequired.classList.add('d-none');
            usageLimitReached.classList.add('d-none');
            querySection.classList.remove('d-none');
        }
    }
    
    showLoginModal() {
        const modal = new bootstrap.Modal(document.getElementById('loginModal'));
        modal.show();
    }
    
    showRegisterModal() {
        const modal = new bootstrap.Modal(document.getElementById('registerModal'));
        modal.show();
    }
    
    async login() {
        const username = document.getElementById('loginUsername').value;
        const password = document.getElementById('loginPassword').value;
        
        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ username, password })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.token = data.access_token;
                localStorage.setItem('access_token', this.token);
                
                // 关闭模态框
                const modal = bootstrap.Modal.getInstance(document.getElementById('loginModal'));
                modal.hide();
                
                // 重新检查认证状态
                await this.checkAuth();
                
                this.showAlert('登录成功！', 'success');
            } else {
                this.showAlert(data.error || '登录失败', 'danger');
            }
        } catch (error) {
            console.error('登录错误:', error);
            this.showAlert('网络错误，请稍后重试', 'danger');
        }
    }
    
    async register() {
        const username = document.getElementById('registerUsername').value;
        const email = document.getElementById('registerEmail').value;
        const password = document.getElementById('registerPassword').value;
        
        try {
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ username, email, password })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.token = data.access_token;
                localStorage.setItem('access_token', this.token);
                
                // 关闭模态框
                const modal = bootstrap.Modal.getInstance(document.getElementById('registerModal'));
                modal.hide();
                
                // 重新检查认证状态
                await this.checkAuth();
                
                this.showAlert('注册成功！', 'success');
            } else {
                this.showAlert(data.error || '注册失败', 'danger');
            }
        } catch (error) {
            console.error('注册错误:', error);
            this.showAlert('网络错误，请稍后重试', 'danger');
        }
    }
    
    logout() {
        this.token = null;
        this.user = null;
        this.subscription = null;
        localStorage.removeItem('access_token');
        this.updateUI();
        this.showAlert('已退出登录', 'info');
    }
    
    async performQuery() {
        const query = document.getElementById('queryInput').value.trim();
        
        if (!query) {
            this.showAlert('请输入查询内容', 'warning');
            return;
        }
        
        try {
            const response = await fetch('/api/rag/query', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${this.token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ query })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // 显示查询结果
                document.getElementById('resultContent').textContent = data.response;
                document.getElementById('usageInfo').textContent = 
                    `本月已使用 ${data.usage_info.monthly_usage}/${data.usage_info.monthly_limit} 次，剩余 ${data.usage_info.remaining} 次`;
                document.getElementById('queryResult').classList.remove('d-none');
                
                // 更新订阅信息
                this.subscription.usage_count = data.usage_info.monthly_usage;
                this.subscription.remaining = data.usage_info.remaining;
                this.updateSubscriptionUI();
                this.updateQueryUI();
                
                // 清空输入框
                document.getElementById('queryInput').value = '';
            } else {
                this.showAlert(data.error || '查询失败', 'danger');
            }
        } catch (error) {
            console.error('查询错误:', error);
            this.showAlert('网络错误，请稍后重试', 'danger');
        }
    }
    
    showAlert(message, type = 'info') {
        // 创建警告框
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // 插入到页面顶部
        const main = document.querySelector('main');
        main.insertBefore(alertDiv, main.firstChild);
        
        // 3秒后自动消失
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 3000);
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', function() {
    window.app = new App();
});