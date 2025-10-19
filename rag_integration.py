"""
RAG系统集成示例
将现有的RAG Demo集成到订阅系统中
"""
import json
import pdfplumber
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class RAGService:
    """RAG服务类，集成到订阅系统中"""
    
    def __init__(self, pdf_path="data.pdf", questions_path="questions.json"):
        self.pdf_path = pdf_path
        self.questions_path = questions_path
        self.pdf_content = []
        self.vectorizer = None
        self.document_vectors = None
        
        self.load_data()
        self.build_index()
    
    def load_data(self):
        """加载PDF内容"""
        try:
            pdf = pdfplumber.open(self.pdf_path)
            for page_idx in range(len(pdf.pages)):
                content = pdf.pages[page_idx].extract_text()
                if content and content.strip():
                    self.pdf_content.append({
                        'page': f'page_{page_idx + 1}',
                        'content': content.strip()
                    })
            pdf.close()
            print(f"已加载 {len(self.pdf_content)} 页PDF内容")
        except Exception as e:
            print(f"加载PDF失败: {e}")
            # 使用示例数据
            self.pdf_content = [
                {
                    'page': 'page_1',
                    'content': '欢迎使用Lynk&Co领克汽车。本手册包含车辆的详细使用说明。'
                },
                {
                    'page': 'page_116', 
                    'content': '前排座椅通风功能可以在炎热天气下为驾驶员和乘客提供舒适的乘坐体验。'
                },
                {
                    'page': 'page_122',
                    'content': '儿童安全座椅固定装置（ISOFIX）位于后排座椅，确保儿童乘车安全。'
                }
            ]
    
    def build_index(self):
        """构建文档索引"""
        if not self.pdf_content:
            return
        
        # 提取所有文档内容
        documents = [doc['content'] for doc in self.pdf_content]
        
        # 使用TF-IDF向量化
        self.vectorizer = TfidfVectorizer(
            stop_words=None,  # 中文不需要英文停用词
            max_features=1000,
            ngram_range=(1, 2)
        )
        
        self.document_vectors = self.vectorizer.fit_transform(documents)
        print(f"已构建文档索引，包含 {len(documents)} 个文档")
    
    def search(self, query, top_k=3):
        """搜索相关文档"""
        if not self.vectorizer or not self.document_vectors.size:
            return []
        
        # 向量化查询
        query_vector = self.vectorizer.transform([query])
        
        # 计算相似度
        similarities = cosine_similarity(query_vector, self.document_vectors).flatten()
        
        # 获取最相似的文档
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0.1:  # 相似度阈值
                results.append({
                    'page': self.pdf_content[idx]['page'],
                    'content': self.pdf_content[idx]['content'],
                    'similarity': float(similarities[idx])
                })
        
        return results
    
    def answer_question(self, question):
        """回答问题"""
        # 搜索相关文档
        relevant_docs = self.search(question, top_k=3)
        
        if not relevant_docs:
            return {
                'answer': '抱歉，我无法在文档中找到相关信息。请尝试重新表述您的问题。',
                'references': [],
                'confidence': 0.0
            }
        
        # 构建答案
        best_doc = relevant_docs[0]
        answer = f"根据文档 {best_doc['page']} 的内容：\n\n{best_doc['content']}"
        
        # 如果有多个相关文档，添加额外信息
        if len(relevant_docs) > 1:
            answer += f"\n\n相关信息还可以在以下页面找到："
            for doc in relevant_docs[1:]:
                answer += f"\n- {doc['page']}: {doc['content'][:100]}..."
        
        return {
            'answer': answer,
            'references': [doc['page'] for doc in relevant_docs],
            'confidence': best_doc['similarity']
        }

# 在app.py中集成RAG服务的示例代码
def integrate_rag_service():
    """
    在app.py中添加以下代码来集成RAG服务：
    
    # 在app.py顶部添加
    from rag_integration import RAGService
    
    # 初始化RAG服务
    rag_service = RAGService()
    
    # 修改rag_query路由
    @app.route('/api/rag/query', methods=['POST'])
    @jwt_required()
    def rag_query():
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
        
        # 使用RAG服务回答问题
        result = rag_service.answer_question(query)
        
        # 记录使用
        UsageRecord.record_usage(
            user_id=user_id,
            service_type='rag_query',
            query_text=query,
            response_length=len(result['answer'])
        )
        
        return jsonify({
            'query': query,
            'answer': result['answer'],
            'references': result['references'],
            'confidence': result['confidence'],
            'usage_info': {
                'monthly_usage': user.monthly_usage_count + 1,
                'monthly_limit': user.current_subscription.monthly_limit,
                'remaining': user.current_subscription.monthly_limit - user.monthly_usage_count - 1
            }
        }), 200
    """
    pass

if __name__ == '__main__':
    # 测试RAG服务
    rag = RAGService()
    
    # 测试查询
    test_questions = [
        "前排座椅通风功能在哪里？",
        "儿童安全座椅怎么安装？",
        "如何使用空调系统？"
    ]
    
    print("=== RAG服务测试 ===")
    for question in test_questions:
        print(f"\n问题: {question}")
        result = rag.answer_question(question)
        print(f"答案: {result['answer']}")
        print(f"参考页面: {result['references']}")
        print(f"置信度: {result['confidence']:.3f}")
        print("-" * 50)