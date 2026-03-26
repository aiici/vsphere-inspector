"""
vSphere AI 智能巡检系统 - 生产环境版本
支持真实 vCenter 连接、认证、日志、Docker 部署
"""
import json
import os
import subprocess
import threading
import time
import signal
import sys
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from dataclasses import asdict

# 导入配置和日志
from config import AppConfig, ConfigManager
from logger import setup_logger, get_logger
from middleware import AuthMiddleware, CORSMiddleware, ErrorHandler, SecurityMiddleware

# 导入巡检引擎
from inspector import MockInspector, TASK_CATALOG, InspectionReport
from production_inspector import ProductionInspector

# 初始化配置
config = AppConfig.load()
config_manager = ConfigManager(config)

# 设置日志
logger = setup_logger(
    name="app",
    logs_dir=config.logs_dir,
    log_level=config.log_level,
    max_bytes=config.log_max_bytes,
    backup_count=config.log_backup_count
)

# 创建 Flask 应用
app = Flask(__name__, static_folder='static', static_url_path='')
app.config['SECRET_KEY'] = config.secret_key
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# 启用 CORS
CORS(app, resources={r"/*": {"origins": "*"}})

# 注册错误处理器
error_handler = ErrorHandler()
error_handler.register_handlers(app)

# 初始化认证中间件（如果启用）
auth_middleware = None
if config.enable_auth:
    auth_middleware = AuthMiddleware(config.secret_key, config.session_timeout)

# 全局状态
state = {
    "status": "idle",        # idle / running / paused / done / error
    "progress": 0,
    "total": 0,
    "current": "",
    "logs": [],
    "report": None,
    "report_path": None,
    "start_time": None,
}
state_lock = threading.Lock()
inspector_ref = [None]


# ─── 工具函数 ─────────────────────────────────

def update_state(**kwargs):
    """更新全局状态"""
    with state_lock:
        state.update(kwargs)


def progress_cb(info):
    """进度回调"""
    with state_lock:
        state["progress"] = info["step"]
        state["total"] = info["total"]
        state["current"] = info.get("current_task", "")
        if "log" in info:
            state["logs"].append(info["log"])
            if len(state["logs"]) > 200:
                state["logs"] = state["logs"][-200:]
        if info.get("status") == "done":
            state["status"] = "done"
            logger.info("巡检任务完成")


def cleanup_old_reports():
    """清理过期报告"""
    try:
        now = time.time()
        for file in config.reports_dir.glob("report_*.docx"):
            if file.stat().st_mtime < now - config.report_retention_days * 86400:
                file.unlink()
                logger.info(f"删除过期报告: {file.name}")
    except Exception as e:
        logger.error(f"清理过期报告失败: {e}")


def graceful_shutdown(signum=None, frame=None):
    """优雅关闭"""
    logger.info("正在优雅关闭...")
    if inspector_ref[0]:
        inspector_ref[0].stop()
    sys.exit(0)


# 注册信号处理
signal.signal(signal.SIGTERM, graceful_shutdown)
signal.signal(signal.SIGINT, graceful_shutdown)


# ─── API 路由 ─────────────────────────────────

@app.route("/")
def index():
    """主页"""
    return send_from_directory("static", "index.html")


@app.route("/api/health")
def health_check():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "vcenter_connected": config.vcenter is not None
    })


@app.route("/api/config")
def get_config():
    """获取配置（仅非敏感信息）"""
    if auth_middleware:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not auth_middleware.verify_token(token):
            return jsonify({'error': '未授权'}), 401
    
    config_data = {
        "vcenter_host": config.vcenter.host if config.vcenter else None,
        "vcenter_connected": config.vcenter is not None,
        "auth_enabled": config.enable_auth,
        "inspection_timeout": config.inspection_timeout
    }
    return jsonify(config_data)


@app.route("/api/config/vcenter", methods=["POST"])
def save_vcenter_config():
    """保存 vCenter 配置"""
    data = request.json
    if not data:
        return jsonify({'error': '缺少配置数据'}), 400

    try:
        from config import vCenterConfig
        vc_config = vCenterConfig(
            host=data.get('host', ''),
            port=data.get('port', 443),
            username=data.get('username', ''),
            password=data.get('password', ''),
            verify_ssl=data.get('verify_ssl', True)
        )
        config_manager.save_vcenter_config(vc_config)

        # 重新加载配置
        new_vcenter = config_manager.load_vcenter_config()
        if new_vcenter:
            config.vcenter = new_vcenter

        logger.info(f"vCenter 配置已更新: {vc_config.host}")
        return jsonify({'ok': True})
    except Exception as e:
        logger.error(f"保存 vCenter 配置失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route("/api/config/vcenter/test", methods=["POST"])
def test_vcenter_connection():
    """测试 vCenter 连接"""
    data = request.json
    if not data:
        return jsonify({'error': '缺少配置数据'}), 400

    try:
        from config import vCenterConfig
        vc_config = vCenterConfig(
            host=data.get('host', ''),
            port=data.get('port', 443),
            username=data.get('username', ''),
            password=data.get('password', ''),
            verify_ssl=data.get('verify_ssl', True)
        )

        # 创建临时客户端测试连接
        from vsphere_client import vSphereClient
        client = vSphereClient(vc_config)

        if client.connect():
            # 获取基本信息
            version = "未知"
            clusters = 0

            if client.content:
                version = client.content.about.version
                try:
                    container = client.content.viewManager.CreateContainerView(
                        client.content.rootFolder, [vim.ClusterComputeResource], True
                    )
                    clusters = len(container.view)
                    container.Destroy()
                except:
                    pass

            client.disconnect()
            logger.info(f"vCenter 连接测试成功: {vc_config.host}")
            return jsonify({
                'ok': True,
                'version': version,
                'clusters': clusters
            })
        else:
            return jsonify({'ok': False, 'error': '连接失败，请检查主机、用户名和密码'})
    except Exception as e:
        logger.error(f"vCenter 连接测试失败: {e}")
        return jsonify({'ok': False, 'error': str(e)}), 500


@app.route("/api/config/datacenters")
def get_datacenters():
    """获取数据中心列表"""
    try:
        from vsphere_client import PYVMI_AVAILABLE
    except ImportError:
        PYVMI_AVAILABLE = False

    if not config.vcenter or not PYVMI_AVAILABLE:
        return jsonify({'ok': False, 'error': '未配置 vCenter 或 pyVmomi 未安装'})

    try:
        from pyVmomi import vim
        from vsphere_client import vSphereClient
        client = vSphereClient(config.vcenter)

        if client.connect():
            try:
                # 获取所有数据中心
                container = client.content.viewManager.CreateContainerView(
                    client.content.rootFolder, [vim.Datacenter], True
                )
                datacenters = [{'name': dc.name} for dc in container.view]
                container.Destroy()

                logger.info(f"获取到 {len(datacenters)} 个数据中心")
                return jsonify({
                    'ok': True,
                    'datacenters': datacenters
                })
            finally:
                client.disconnect()
    except Exception as e:
        logger.error(f"获取数据中心列表失败: {e}", exc_info=True)
        return jsonify({'ok': False, 'error': str(e)}), 500


@app.route("/api/config/inspection", methods=["POST"])
def save_inspection_config():
    """保存巡检配置"""
    data = request.json
    if not data:
        return jsonify({'error': '缺少配置数据'}), 400

    try:
        # 保存到配置文件（可以扩展到 config.py）
        target_dc = data.get('target_dc', 'all')
        target_cluster = data.get('target_cluster', 'all')
        timeout = data.get('timeout', 1800)
        retention = data.get('report_retention', 7)

        # 更新内存配置
        config.inspection_timeout = timeout
        config.report_retention_days = retention

        logger.info(f"巡检配置已更新: DC={target_dc}, Cluster={target_cluster}, Timeout={timeout}s, Retention={retention}d")
        return jsonify({'ok': True})
    except Exception as e:
        logger.error(f"保存巡检配置失败: {e}")
        return jsonify({'error': str(e)}), 500


@app.route("/api/auth/login", methods=["POST"])
def login():
    """登录（如果启用认证）"""
    if not config.enable_auth:
        return jsonify({'error': '认证未启用'}), 400
    
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    # 简化版本：实际应该从数据库验证
    if username == "admin" and password == "admin":
        token = auth_middleware.generate_token(username)
        logger.info(f"用户 {username} 登录成功")
        return jsonify({'token': token, 'username': username})
    
    logger.warning(f"登录失败: {username}")
    return jsonify({'error': '用户名或密码错误'}), 401


@app.route("/api/tasks")
def get_tasks():
    """获取巡检任务列表"""
    preset = request.args.get("preset", "full")
    filter_map = {
        "full": None,
        "perf": ["计算资源", "存储资源", "网络资源"],
        "security": ["安全合规"],
        "network": ["网络资源", "高可用"],
        "capacity": ["容量规划", "存储资源"],
    }
    cats = filter_map.get(preset)
    tasks = []
    for cat, name, prio, desc in TASK_CATALOG:
        if cats is None or cat in cats:
            tasks.append({"category": cat, "name": name, "priority": prio, "desc": desc})
    return jsonify(tasks)


@app.route("/api/scope")
def get_scope():
    """获取巡检范围（主机和虚拟机数量）"""
    if not config.vcenter:
        # Demo 模式返回模拟数据
        return jsonify({
            'ok': True,
            'demo_mode': True,
            'hosts': 0,
            'vms': 0,
            'datacenters': 0,
            'clusters': 0
        })

    try:
        from pyVmomi import vim
        from vsphere_client import vSphereClient
        client = vSphereClient(config.vcenter)

        if client.connect():
            try:
                # 获取主机数量
                host_container = client.content.viewManager.CreateContainerView(
                    client.content.rootFolder, [vim.HostSystem], True
                )
                hosts = len(host_container.view)
                host_container.Destroy()

                # 获取虚拟机数量
                vm_container = client.content.viewManager.CreateContainerView(
                    client.content.rootFolder, [vim.VirtualMachine], True
                )
                vms = len(vm_container.view)
                vm_container.Destroy()

                # 获取数据中心数量
                dc_container = client.content.viewManager.CreateContainerView(
                    client.content.rootFolder, [vim.Datacenter], True
                )
                datacenters = len(dc_container.view)
                dc_container.Destroy()

                # 获取集群数量
                cluster_container = client.content.viewManager.CreateContainerView(
                    client.content.rootFolder, [vim.ClusterComputeResource], True
                )
                clusters = len(cluster_container.view)
                cluster_container.Destroy()

                return jsonify({
                    'ok': True,
                    'demo_mode': False,
                    'hosts': hosts,
                    'vms': vms,
                    'datacenters': datacenters,
                    'clusters': clusters
                })
            finally:
                client.disconnect()
    except Exception as e:
        logger.error(f"获取巡检范围失败: {e}")
        return jsonify({'ok': False, 'error': str(e)}), 500


@app.route("/api/start", methods=["POST"])
def start_inspection():
    """开始巡检"""
    data = request.json or {}
    selected = data.get("tasks", [t[1] for t in TASK_CATALOG])
    use_demo = data.get("use_demo", False)  # 是否使用 demo 模式

    with state_lock:
        if state["status"] == "running":
            return jsonify({"error": "巡检已在运行"}), 400
        state.update({
            "status": "running",
            "progress": 0,
            "total": len(selected),
            "current": "",
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 巡检系统启动，共 {len(selected)} 项任务"],
            "report": None,
            "report_path": None,
            "start_time": time.time(),
        })

    def run():
        try:
            # 根据配置选择巡检器（默认优先使用真实 vCenter 连接）
            if use_demo:
                logger.info("强制使用 Demo 模式进行巡检")
                insp = MockInspector(selected, progress_cb)
            elif config.vcenter:
                logger.info(f"使用真实 vCenter 连接: {config.vcenter.host}")
                insp = ProductionInspector(
                    selected, 
                    progress_cb, 
                    config.vcenter,
                    timeout=config.inspection_timeout
                )
            else:
                logger.info("未配置 vCenter，使用 Demo 模式进行巡检")
                insp = MockInspector(selected, progress_cb)
            
            inspector_ref[0] = insp
            report = insp.run()
            report_dict = asdict(report)
            
            with state_lock:
                state["report"] = report_dict
            
            # 生成 Word 报告
            generate_word(report_dict)
            
            # 清理过期报告
            cleanup_old_reports()
            
        except Exception as e:
            logger.error(f"巡检执行失败: {e}", exc_info=True)
            update_state(status="error", current=str(e))

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return jsonify({"ok": True})


@app.route("/api/stop", methods=["POST"])
def stop_inspection():
    """停止巡检"""
    if inspector_ref[0]:
        inspector_ref[0].stop()
    update_state(status="idle")
    logger.info("巡检已停止")
    return jsonify({"ok": True})


@app.route("/api/status")
def get_status():
    """获取巡检状态"""
    with state_lock:
        pct = round(state["progress"] / state["total"] * 100) if state["total"] else 0
        elapsed = round(time.time() - state["start_time"], 1) if state["start_time"] else 0
        return jsonify({
            "status": state["status"],
            "progress": state["progress"],
            "total": state["total"],
            "percent": pct,
            "current": state["current"],
            "logs": state["logs"][-30:],
            "has_report": state["report"] is not None,
            "report_path": state["report_path"],
            "elapsed": elapsed,
        })


@app.route("/api/report")
def get_report():
    """获取巡检报告"""
    with state_lock:
        if state["report"] is None:
            return jsonify({"error": "报告未生成"}), 404
        return jsonify(state["report"])


@app.route("/api/download")
def download_report():
    """下载报告"""
    with state_lock:
        path = state["report_path"]
    if not path or not os.path.exists(path):
        return jsonify({"error": "报告文件不存在"}), 404
    
    filename = f"vSphere巡检报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
    return send_file(
        path, 
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


def generate_word(report_dict):
    """生成 Word 报告"""
    try:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_path = config.reports_dir / f"report_{ts}.json"
        docx_path = config.reports_dir / f"report_{ts}.docx"
        script_path = os.path.join(os.path.dirname(__file__), "gen_report.js")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_dict, f, ensure_ascii=False, default=str)

        result = subprocess.run(
            ["node", script_path, str(json_path), str(docx_path)],
            capture_output=True, 
            text=True,
            encoding='utf-8',
            timeout=60
        )
        
        if result.returncode == 0 and os.path.exists(docx_path):
            update_state(report_path=str(docx_path))
            with state_lock:
                state["logs"].append(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Word 报告已生成，可下载")
            logger.info(f"Word 报告已生成: {docx_path}")
        else:
            err = result.stderr[:200] if result.stderr else "未知错误"
            with state_lock:
                state["logs"].append(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠ 报告生成失败：{err}")
            logger.error(f"Word 报告生成失败: {err}")
    except Exception as e:
        logger.error(f"报告生成异常: {e}", exc_info=True)
        with state_lock:
            state["logs"].append(f"报告生成异常：{e}")


if __name__ == "__main__":
    # 尝试加载 vCenter 配置（在启动日志之前）
    vcenter_config = config_manager.load_vcenter_config()
    if vcenter_config:
        config.vcenter = vcenter_config
    
    logger.info("="*55)
    logger.info("  vSphere AI 巡检系统（生产环境版本）")
    logger.info(f"  访问地址: http://localhost:{config.port}")
    logger.info(f"  vCenter 连接: {'已配置 - ' + config.vcenter.host if config.vcenter else '未配置（使用 Demo 模式）'}")
    logger.info(f"  认证: {'启用' if config.enable_auth else '禁用'}")
    logger.info("="*55)
    
    app.run(
        host=config.host, 
        port=config.port, 
        debug=config.debug, 
        threaded=True,
        use_reloader=False
    )
