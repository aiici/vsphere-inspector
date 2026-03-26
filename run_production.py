#!/usr/bin/env python3
"""
生产环境启动脚本
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    # 设置环境变量
    os.environ.setdefault('FLASK_ENV', 'production')
    
    # 启动应用
    from app_production import app, config, logger, config_manager
    
    logger.info("="*55)
    logger.info("  vSphere AI 巡检系统（生产环境版本）")
    logger.info(f"  访问地址: http://localhost:{config.port}")
    
    # 尝试加载 vCenter 配置
    vcenter_config = config_manager.load_vcenter_config()
    if vcenter_config:
        config.vcenter = vcenter_config
        logger.info(f"  vCenter 连接: 已配置 - {vcenter_config.host}")
    else:
        logger.info("  vCenter 连接: 未配置（使用 Demo 模式）")
    
    logger.info(f"  认证: {'启用' if config.enable_auth else '禁用'}")
    logger.info("="*55)
    
    logger.info(f"启动生产环境服务: {config.host}:{config.port}")
    
    try:
        app.run(
            host=config.host,
            port=config.port,
            debug=config.debug,
            threaded=True,
            use_reloader=False
        )
    except KeyboardInterrupt:
        logger.info("服务已停止")
    except Exception as e:
        logger.error(f"启动失败: {e}", exc_info=True)
        sys.exit(1)
