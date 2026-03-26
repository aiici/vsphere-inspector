"""
配置管理模块
支持环境变量和配置文件
"""
import os
import logging
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field
import json
from cryptography.fernet import Fernet

@dataclass
class vCenterConfig:
    """vCenter 连接配置"""
    host: str
    port: int = 443
    username: str = ""
    password: str = ""
    verify_ssl: bool = True
    
    @classmethod
    def from_dict(cls, data: dict) -> 'vCenterConfig':
        return cls(
            host=data.get('host', ''),
            port=data.get('port', 443),
            username=data.get('username', ''),
            password=data.get('password', ''),
            verify_ssl=data.get('verify_ssl', False)
        )

@dataclass
class AppConfig:
    """应用配置"""
    # Flask 配置
    host: str = "0.0.0.0"
    port: int = 5050
    debug: bool = False
    
    # 工作目录
    base_dir: Path = field(default_factory=lambda: Path(__file__).parent)
    reports_dir: Path = field(init=False)
    logs_dir: Path = field(init=False)
    config_dir: Path = field(init=False)
    
    # 日志配置
    log_level: str = "INFO"
    log_max_bytes: int = 10 * 1024 * 1024  # 10MB
    log_backup_count: int = 5
    
    # vCenter 配置
    vcenter: Optional[vCenterConfig] = None
    
    # 巡检配置
    inspection_timeout: int = 1800  # 30分钟
    max_concurrent_tasks: int = 1
    
    # 安全配置
    secret_key: str = ""
    session_timeout: int = 3600  # 1小时
    enable_auth: bool = False
    
    # 报告配置
    report_retention_days: int = 30
    
    def __post_init__(self):
        self.reports_dir = self.base_dir / "reports"
        self.logs_dir = self.base_dir / "logs"
        self.config_dir = self.base_dir / "config"
        
        # 创建必要目录
        for dir_path in [self.reports_dir, self.logs_dir, self.config_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def load(cls, config_file: Optional[str] = None) -> 'AppConfig':
        """加载配置"""
        config = cls()
        
        # 从环境变量加载
        config._load_from_env()
        
        # 从配置文件加载
        if config_file:
            config._load_from_file(config_file)
        
        # 生成 secret key（如果未设置）
        if not config.secret_key:
            config.secret_key = os.urandom(32).hex()
        
        return config
    
    def _load_from_env(self):
        """从环境变量加载配置"""
        self.host = os.getenv("FLASK_HOST", self.host)
        self.port = int(os.getenv("FLASK_PORT", self.port))
        self.debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", self.log_level)
        self.enable_auth = os.getenv("ENABLE_AUTH", "false").lower() == "true"
        
        # vCenter 配置
        if os.getenv("VCENTER_HOST"):
            self.vcenter = vCenterConfig(
                host=os.getenv("VCENTER_HOST"),
                port=int(os.getenv("VCENTER_PORT", "443")),
                username=os.getenv("VCENTER_USERNAME", ""),
                password=os.getenv("VCENTER_PASSWORD", ""),
                verify_ssl=os.getenv("VCENTER_VERIFY_SSL", "true").lower() == "true"
            )
    
    def _load_from_file(self, config_file: str):
        """从配置文件加载"""
        config_path = Path(config_file)
        if not config_path.exists():
            # 尝试默认位置
            config_path = self.config_dir / "config.json"
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Flask 配置
                self.host = data.get('flask', {}).get('host', self.host)
                self.port = data.get('flask', {}).get('port', self.port)
                self.debug = data.get('flask', {}).get('debug', self.debug)
                
                # 日志配置
                log_cfg = data.get('logging', {})
                self.log_level = log_cfg.get('level', self.log_level)
                self.log_max_bytes = log_cfg.get('max_bytes', self.log_max_bytes)
                self.log_backup_count = log_cfg.get('backup_count', self.log_backup_count)
                
                # vCenter 配置
                if 'vcenter' in data and data['vcenter']:
                    self.vcenter = vCenterConfig.from_dict(data['vcenter'])
                
                # 安全配置
                security = data.get('security', {})
                self.enable_auth = security.get('enable_auth', self.enable_auth)
                self.session_timeout = security.get('session_timeout', self.session_timeout)
                self.secret_key = security.get('secret_key', self.secret_key)
                
                # 巡检配置
                inspection = data.get('inspection', {})
                self.inspection_timeout = inspection.get('timeout', self.inspection_timeout)
                self.max_concurrent_tasks = inspection.get('max_concurrent_tasks', self.max_concurrent_tasks)
                
            except Exception as e:
                logging.error(f"加载配置文件失败: {e}")
    
    def save(self, config_file: Optional[str] = None):
        """保存配置到文件"""
        if config_file is None:
            config_file = self.config_dir / "config.json"
        
        data = {
            'flask': {
                'host': self.host,
                'port': self.port,
                'debug': self.debug
            },
            'logging': {
                'level': self.log_level,
                'max_bytes': self.log_max_bytes,
                'backup_count': self.log_backup_count
            },
            'vcenter': {
                'host': self.vcenter.host,
                'port': self.vcenter.port,
                'username': self.vcenter.username,
                'password': self.vcenter.password,
                'verify_ssl': self.vcenter.verify_ssl
            } if self.vcenter else None,
            'security': {
                'enable_auth': self.enable_auth,
                'session_timeout': self.session_timeout,
                'secret_key': self.secret_key
            },
            'inspection': {
                'timeout': self.inspection_timeout,
                'max_concurrent_tasks': self.max_concurrent_tasks
            }
        }
        
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config: AppConfig):
        self.config = config
        self._fernet: Optional[Fernet] = None
    
    @property
    def fernet(self) -> Fernet:
        """获取加密密钥"""
        if self._fernet is None:
            key_file = self.config.config_dir / "encryption.key"
            if key_file.exists():
                key = key_file.read_bytes()
            else:
                key = Fernet.generate_key()
                key_file.write_bytes(key)
                key_file.chmod(0o600)
            self._fernet = Fernet(key)
        return self._fernet
    
    def encrypt_password(self, password: str) -> str:
        """加密密码"""
        return self.fernet.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted: str) -> str:
        """解密密码"""
        return self.fernet.decrypt(encrypted.encode()).decode()
    
    def save_vcenter_config(self, config: vCenterConfig):
        """保存 vCenter 配置（加密密码）"""
        if config.password:
            encrypted = self.encrypt_password(config.password)
            config.password = encrypted
        
        data = {
            'host': config.host,
            'port': config.port,
            'username': config.username,
            'password': config.password,
            'verify_ssl': config.verify_ssl
        }
        
        config_file = self.config.config_dir / "vcenter.json"
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        config_file.chmod(0o600)
    
    def load_vcenter_config(self) -> Optional[vCenterConfig]:
        """加载 vCenter 配置"""
        config_file = self.config.config_dir / "vcenter.json"
        
        if not config_file.exists():
            return None
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 尝试解密密码（如果是加密的）
            if data.get('password'):
                try:
                    data['password'] = self.decrypt_password(data['password'])
                except Exception:
                    # 如果解密失败，假设是明文密码，保持原样
                    pass
            
            return vCenterConfig.from_dict(data)
        except Exception as e:
            logging.error(f"加载 vCenter 配置文件失败: {e}")
            return None
