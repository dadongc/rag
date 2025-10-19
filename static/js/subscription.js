// 订阅相关JavaScript
class SubscriptionManager {
    constructor() {
        this.init();
    }
    
    init() {
        this.bindEvents();
    }
    
    bindEvents() {
        // 创建订阅按钮
        document.getElementById('createSubscriptionBtn').addEventListener('click', () => {
            this.showSubscriptionModal();
        });
        
        // 立即订阅按钮
        document.getElementById('subscribeNowBtn').addEventListener('click', () => {
            this.showSubscriptionModal();
        });
        
        // 确认订阅按钮
        document.getElementById('confirmSubscriptionBtn').addEventListener('click', () => {
            this.createSubscription();
        });
        
        // 续费按钮
        document.getElementById('renewSubscriptionBtn').addEventListener('click', () => {
            this.renewSubscription();
        });
        
        // 取消订阅按钮
        document.getElementById('cancelSubscriptionBtn').addEventListener('click', () => {
            this.cancelSubscription();
        });
    }
    
    showSubscriptionModal() {
        if (!window.app.user) {
            window.app.showAlert('请先登录', 'warning');
            window.app.showLoginModal();
            return;
        }
        
        const modal = new bootstrap.Modal(document.getElementById('subscriptionModal'));
        modal.show();
    }
    
    async createSubscription() {
        const paymentMethod = document.querySelector('input[name="paymentMethod"]:checked').value;
        
        try {
            // 1. 创建订阅
            const subscriptionResponse = await fetch('/api/subscription/create', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.app.token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ plan_type: 'monthly' })
            });
            
            const subscriptionData = await subscriptionResponse.json();
            
            if (!subscriptionResponse.ok) {
                throw new Error(subscriptionData.error || '创建订阅失败');
            }
            
            // 2. 创建支付订单
            const paymentResponse = await fetch('/api/payment/create', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${window.app.token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    subscription_id: subscriptionData.subscription.id,
                    payment_method: paymentMethod
                })
            });
            
            const paymentData = await paymentResponse.json();
            
            if (!paymentResponse.ok) {
                throw new Error(paymentData.error || '创建支付订单失败');
            }
            
            // 3. 跳转到支付页面
            if (paymentMethod === 'alipay') {
                window.open(paymentData.payment_url, '_blank');
            } else if (paymentMethod === 'wechat') {
                this.showWechatQRCode(paymentData.qr_code);
            }
            
            // 关闭模态框
            const modal = bootstrap.Modal.getInstance(document.getElementById('subscriptionModal'));
            modal.hide();
            
            window.app.showAlert('支付订单已创建，请完成支付', 'info');
            
        } catch (error) {
            console.error('创建订阅错误:', error);
            window.app.showAlert(error.message || '创建订阅失败', 'danger');
        }
    }
    
    showWechatQRCode(qrCode) {
        // 创建微信支付二维码模态框
        const modalHtml = `
            <div class="modal fade" id="wechatPayModal" tabindex="-1">
                <div class="modal-dialog modal-sm">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">微信支付</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body text-center">
                            <p>请使用微信扫描二维码支付</p>
                            <img src="data:image/png;base64,${qrCode}" alt="微信支付二维码" class="img-fluid">
                            <p class="text-muted mt-2">支付完成后页面将自动刷新</p>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        const modal = new bootstrap.Modal(document.getElementById('wechatPayModal'));
        modal.show();
        
        // 模态框关闭时移除DOM元素
        document.getElementById('wechatPayModal').addEventListener('hidden.bs.modal', function() {
            this.remove();
        });
    }
    
    async renewSubscription() {
        if (!window.app.subscription) {
            window.app.showAlert('没有找到订阅信息', 'warning');
            return;
        }
        
        if (confirm('确定要续费一个月吗？费用为50元。')) {
            try {
                const response = await fetch('/api/subscription/renew', {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${window.app.token}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        subscription_id: window.app.subscription.id
                    })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    window.app.showAlert('续费成功！', 'success');
                    // 刷新用户信息
                    await window.app.checkAuth();
                } else {
                    window.app.showAlert(data.error || '续费失败', 'danger');
                }
            } catch (error) {
                console.error('续费错误:', error);
                window.app.showAlert('网络错误，请稍后重试', 'danger');
            }
        }
    }
    
    async cancelSubscription() {
        if (!window.app.subscription) {
            window.app.showAlert('没有找到订阅信息', 'warning');
            return;
        }
        
        if (confirm('确定要取消订阅吗？取消后将无法使用服务，但已付费的时间仍然有效。')) {
            try {
                const response = await fetch(`/api/subscription/${window.app.subscription.id}/cancel`, {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${window.app.token}`,
                        'Content-Type': 'application/json'
                    }
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    window.app.showAlert('订阅已取消', 'info');
                    // 刷新用户信息
                    await window.app.checkAuth();
                } else {
                    window.app.showAlert(data.error || '取消订阅失败', 'danger');
                }
            } catch (error) {
                console.error('取消订阅错误:', error);
                window.app.showAlert('网络错误，请稍后重试', 'danger');
            }
        }
    }
}

// 初始化订阅管理器
document.addEventListener('DOMContentLoaded', function() {
    window.subscriptionManager = new SubscriptionManager();
});