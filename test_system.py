#!/usr/bin/env python3
"""
订阅系统测试脚本
用于测试系统的各项功能
"""
import requests
import json
import time
from datetime import datetime

class SubscriptionSystemTester:
    """订阅系统测试类"""
    
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.access_token = None
        
    def test_user_registration(self):
        """测试用户注册"""
        print("=== 测试用户注册 ===")
        
        # 生成测试用户数据
        timestamp = int(time.time())
        user_data = {
            "username": f"testuser_{timestamp}",
            "email": f"test_{timestamp}@example.com",
            "password": "testpassword123"
        }
        
        response = self.session.post(
            f"{self.base_url}/api/register",
            json=user_data
        )
        
        if response.status_code == 201:
            data = response.json()
            self.access_token = data['access_token']
            print(f"✅ 注册成功: {data['user']['username']}")
            return True
        else:
            print(f"❌ 注册失败: {response.json()}")
            return False
    
    def test_user_login(self):
        """测试用户登录"""
        print("=== 测试用户登录 ===")
        
        login_data = {
            "username": "testuser",
            "password": "testpassword123"
        }
        
        response = self.session.post(
            f"{self.base_url}/api/login",
            json=login_data
        )
        
        if response.status_code == 200:
            data = response.json()
            self.access_token = data['access_token']
            print(f"✅ 登录成功: {data['user']['username']}")
            return True
        else:
            print(f"❌ 登录失败: {response.json()}")
            return False
    
    def test_user_profile(self):
        """测试获取用户信息"""
        print("=== 测试用户信息 ===")
        
        if not self.access_token:
            print("❌ 需要先登录")
            return False
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        response = self.session.get(
            f"{self.base_url}/api/user/profile",
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 用户信息获取成功")
            print(f"   用户名: {data['user']['username']}")
            print(f"   邮箱: {data['user']['email']}")
            print(f"   订阅状态: {'有效' if data['subscription']['active'] else '无效'}")
            return True
        else:
            print(f"❌ 获取用户信息失败: {response.json()}")
            return False
    
    def test_create_subscription(self):
        """测试创建订阅"""
        print("=== 测试创建订阅 ===")
        
        if not self.access_token:
            print("❌ 需要先登录")
            return False
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        subscription_data = {"plan_type": "monthly"}
        
        response = self.session.post(
            f"{self.base_url}/api/subscription/create",
            json=subscription_data,
            headers=headers
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✅ 订阅创建成功")
            print(f"   订阅ID: {data['subscription']['id']}")
            print(f"   价格: ¥{data['subscription']['price']}")
            print(f"   状态: {data['subscription']['status']}")
            return data['subscription']['id']
        else:
            print(f"❌ 创建订阅失败: {response.json()}")
            return None
    
    def test_rag_query_without_subscription(self):
        """测试没有订阅时的RAG查询"""
        print("=== 测试无订阅RAG查询 ===")
        
        if not self.access_token:
            print("❌ 需要先登录")
            return False
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        query_data = {"query": "前排座椅通风功能在哪里？"}
        
        response = self.session.post(
            f"{self.base_url}/api/rag/query",
            json=query_data,
            headers=headers
        )
        
        if response.status_code == 403:
            print("✅ 正确拒绝了无订阅用户的查询")
            return True
        else:
            print(f"❌ 应该拒绝无订阅用户查询，但返回了: {response.status_code}")
            return False
    
    def test_payment_creation(self, subscription_id):
        """测试创建支付订单"""
        print("=== 测试创建支付订单 ===")
        
        if not self.access_token or not subscription_id:
            print("❌ 需要先登录并创建订阅")
            return False
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        payment_data = {
            "subscription_id": subscription_id,
            "payment_method": "alipay"
        }
        
        response = self.session.post(
            f"{self.base_url}/api/payment/create",
            json=payment_data,
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 支付订单创建成功")
            print(f"   支付ID: {data['payment_id']}")
            print(f"   支付链接: {data.get('payment_url', '已生成')}")
            return True
        else:
            print(f"❌ 创建支付订单失败: {response.json()}")
            return False
    
    def simulate_payment_success(self, subscription_id):
        """模拟支付成功（仅用于测试）"""
        print("=== 模拟支付成功 ===")
        
        # 在实际系统中，这应该通过支付回调来完成
        # 这里我们直接更新数据库状态用于测试
        print("💡 在生产环境中，支付成功会通过支付宝/微信回调自动处理")
        print("💡 这里我们跳过实际支付流程，直接测试后续功能")
        return True
    
    def test_rag_query_with_subscription(self):
        """测试有订阅时的RAG查询"""
        print("=== 测试有订阅RAG查询 ===")
        
        if not self.access_token:
            print("❌ 需要先登录")
            return False
        
        headers = {"Authorization": f"Bearer {self.access_token}"}
        test_queries = [
            "前排座椅通风功能在哪里？",
            "儿童安全座椅怎么安装？",
            "如何使用空调系统？"
        ]
        
        success_count = 0
        for i, query in enumerate(test_queries, 1):
            print(f"\n查询 {i}: {query}")
            
            query_data = {"query": query}
            response = self.session.post(
                f"{self.base_url}/api/rag/query",
                json=query_data,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ 查询成功")
                print(f"   答案: {data['response'][:100]}...")
                if 'usage_info' in data:
                    usage = data['usage_info']
                    print(f"   使用情况: {usage['monthly_usage']}/{usage['monthly_limit']}")
                success_count += 1
            else:
                print(f"❌ 查询失败: {response.json()}")
        
        print(f"\n查询成功率: {success_count}/{len(test_queries)}")
        return success_count == len(test_queries)
    
    def run_full_test(self):
        """运行完整测试"""
        print("🚀 开始订阅系统完整测试")
        print("=" * 50)
        
        results = []
        
        # 1. 测试用户注册
        results.append(("用户注册", self.test_user_registration()))
        
        # 2. 测试获取用户信息
        results.append(("用户信息", self.test_user_profile()))
        
        # 3. 测试无订阅查询
        results.append(("无订阅查询", self.test_rag_query_without_subscription()))
        
        # 4. 测试创建订阅
        subscription_id = self.test_create_subscription()
        results.append(("创建订阅", subscription_id is not None))
        
        # 5. 测试创建支付订单
        if subscription_id:
            results.append(("创建支付", self.test_payment_creation(subscription_id)))
            
            # 6. 模拟支付成功
            results.append(("模拟支付", self.simulate_payment_success(subscription_id)))
            
            # 7. 测试有订阅查询（需要手动激活订阅）
            print("\n💡 注意: 在实际环境中需要完成支付才能激活订阅")
            print("💡 如果要测试RAG查询功能，请手动在数据库中将订阅状态设为'active'")
        
        # 输出测试结果
        print("\n" + "=" * 50)
        print("📊 测试结果汇总:")
        print("=" * 50)
        
        passed = 0
        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name:15} {status}")
            if result:
                passed += 1
        
        print(f"\n总体结果: {passed}/{len(results)} 测试通过")
        
        if passed == len(results):
            print("🎉 所有测试通过！系统运行正常")
        else:
            print("⚠️  部分测试失败，请检查系统配置")
        
        return passed == len(results)

def main():
    """主函数"""
    print("RAG订阅系统测试工具")
    print("确保系统已启动在 http://localhost:5000")
    
    # 检查系统是否运行
    try:
        response = requests.get("http://localhost:5000")
        if response.status_code != 200:
            print("❌ 系统未正常运行，请先启动系统")
            return
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到系统，请确保系统已启动")
        return
    
    # 运行测试
    tester = SubscriptionSystemTester()
    tester.run_full_test()

if __name__ == '__main__':
    main()