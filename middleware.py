"""
中间件模块 - 认证、安全、CORS 等
"""
import os
import time
from functools import wraps
from typing import Optional, Callable
from flask import request, jsonify, g
import jwt
from datetime import datetime, timedelta
from logger import get_logger

logger = get_logger(__name__)


class AuthMiddleware:
    """认证中间件"""
    
    def __init__(self, secret_key: str, session_timeout: int = 3600):
        self.secret_key = secret_key
        self.session_timeout = session_timeout
    
    def generate_token(self, user_id: str) -> str:
        """生成 JWT token"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(seconds=self.session_timeout),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[dict]:
        """验证 token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token 已过期")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"无效的 token: {e}")
            return None
    
    def auth_required(self, f: Callable) -> Callable:
        """认证装饰器"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = request.headers.get('Authorization')
            
            if not token:
                return jsonify({'error': '缺少认证 token'}), 401
            
            # 移除 "Bearer " 前缀
            if token.startswith('Bearer '):
                token = token[7:]
            
            payload = self.verify_token(token)
            if not payload:
                return jsonify({'error': '认证失败或 token 已过期'}), 401
            
            g.user_id = payload['user_id']
            return f(*args, **kwargs)
        
        return decorated_function


class SecurityMiddleware:
    """安全中间件"""
    
    @staticmethod
    def log_request(f: Callable) -> Callable:
        """请求日志装饰器"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            start_time = time.time()
            
            # 记录请求
            logger.info(
                f"请求: {request.method} {request.path}",
                extra={
                    'method': request.method,
                    'path': request.path,
                    'remote_addr': request.remote_addr,
                    'user_agent': request.headers.get('User-Agent')
                }
            )
            
            response = f(*args, **kwargs)
            
            # 记录响应时间
            duration = time.time() - start_time
            logger.info(
                f"响应: {request.method} {request.path} - 耗时 {duration:.3f}s",
                extra={'duration': duration}
            )
            
            return response
        
        return decorated_function
    
    @staticmethod
    def validate_json(f: Callable) -> Callable:
        """JSON 验证装饰器"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if request.is_json:
                try:
                    request.get_json(force=True)
                except Exception as e:
                    logger.warning(f"JSON 解析失败: {e}")
                    return jsonify({'error': '无效的 JSON 格式'}), 400
            return f(*args, **kwargs)
        
        return decorated_function
    
    @staticmethod
    def rate_limit(max_requests: int = 100, window: int = 60):
        """简单的限流装饰器"""
        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated_function(*args, **kwargs):
                # 这里应该实现实际的限流逻辑（使用 Redis 等）
                # 简化版本仅记录日志
                logger.debug(f"限流检查: {request.path}")
                return f(*args, **kwargs)
            return decorated_function
        return decorator


class CORSMiddleware:
    """CORS 中间件"""
    
    def __init__(
        self,
        allowed_origins: list = None,
        allowed_methods: list = None,
        allowed_headers: list = None
    ):
        self.allowed_origins = allowed_origins or ['*']
        self.allowed_methods = allowed_methods or ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']
        self.allowed_headers = allowed_headers or ['Content-Type', 'Authorization']
    
    def apply(self, app):
        """应用 CORS 到 Flask 应用"""
        from flask import after_this_request
        
        @app.after_request
        def after_request(response):
            origin = request.headers.get('Origin')
            
            # 检查 origin 是否在允许列表中
            if '*' in self.allowed_origins or origin in self.allowed_origins:
                response.headers.add('Access-Control-Allow-Origin', origin if origin else '*')
            
            response.headers.add('Access-Control-Allow-Methods', ', '.join(self.allowed_methods))
            response.headers.add('Access-Control-Allow-Headers', ', '.join(self.allowed_headers))
            response.headers.add('Access-Control-Allow-Credentials', 'true')
            response.headers.add('Access-Control-Max-Age', '3600')
            
            return response
        
        # 处理 OPTIONS 预检请求
        @app.route('/', methods=['OPTIONS'])
        @app.route('/<path:path>', methods=['OPTIONS'])
        def handle_options(path=None):
            return '', 204


class ErrorHandler:
    """错误处理器"""
    
    @staticmethod
    def register_handlers(app):
        """注册错误处理器"""
        
        @app.errorhandler(400)
        def bad_request(e):
            logger.warning(f"400 错误: {e.description}")
            return jsonify({'error': '请求错误', 'message': e.description}), 400
        
        @app.errorhandler(401)
        def unauthorized(e):
            logger.warning(f"401 错误: {e.description}")
            return jsonify({'error': '未授权', 'message': e.description}), 401
        
        @app.errorhandler(403)
        def forbidden(e):
            logger.warning(f"403 错误: {e.description}")
            return jsonify({'error': '禁止访问', 'message': e.description}), 403
        
        @app.errorhandler(404)
        def not_found(e):
            logger.warning(f"404 错误: {request.path}")
            return jsonify({'error': '资源不存在', 'path': request.path}), 404
        
        @app.errorhandler(405)
        def method_not_allowed(e):
            logger.warning(f"405 错误: {request.method} {request.path}")
            return jsonify({'error': '方法不允许', 'method': request.method}), 405
        
        @app.errorhandler(500)
        def internal_error(e):
            logger.error(f"500 错误: {e}", exc_info=True)
            return jsonify({'error': '服务器内部错误'}), 500
        
        @app.errorhandler(Exception)
        def handle_exception(e):
            logger.error(f"未捕获的异常: {e}", exc_info=True)
            return jsonify({'error': '服务器错误', 'message': str(e)}), 500
