#!/usr/bin/env python3
"""
vSphere AI 巡检系统 — 一键启动入口
自动检查依赖 → 启动 Web 服务 → 执行巡检 → 生成报告
"""
import subprocess
import sys
import os
import time
import webbrowser
import threading

BANNER = r"""
╔══════════════════════════════════════════════════════════╗
║          VMware vSphere AI 智能巡检系统                  ║
║          Automated vSphere Health Inspector              ║
╠══════════════════════════════════════════════════════════╣
║  版本: v1.0   模式: Demo (无需真实 vCenter)              ║
║  作者: AI 生成   框架: Flask + pyVmomi + docx.js         ║
╚══════════════════════════════════════════════════════════╝
"""

def check_deps():
    print("🔍 检查依赖...")
    
    # Python Flask
    try:
        import flask
        print(f"  ✓ Flask {flask.__version__}")
    except ImportError:
        print("  ✗ Flask 未安装，正在安装...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "--break-system-packages", "-q"])

    # Node.js + docx
    try:
        r = subprocess.run(["node", "--version"], capture_output=True, text=True)
        print(f"  ✓ Node.js {r.stdout.strip()}")
    except FileNotFoundError:
        print("  ✗ Node.js 未找到，请先安装 Node.js")
        sys.exit(1)

    result = subprocess.run(
        ["npm", "list", "-g", "docx"],
        capture_output=True, text=True
    )
    if "docx" in result.stdout:
        print("  ✓ docx.js (npm global)")
    else:
        print("  ⚠ docx.js 未安装，尝试安装...")
        subprocess.run(["npm", "install", "-g", "docx"], check=False)

    print()

def start_server():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.dirname(os.path.abspath(__file__))
    proc = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
        env=env,
    )
    return proc

def wait_for_server(url="http://localhost:5050", timeout=15):
    import urllib.request
    print("⏳ 等待服务启动", end="", flush=True)
    for _ in range(timeout * 2):
        try:
            urllib.request.urlopen(url, timeout=1)
            print(" ✓")
            return True
        except:
            print(".", end="", flush=True)
            time.sleep(0.5)
    print(" 超时")
    return False

def main():
    print(BANNER)
    check_deps()

    print("🚀 启动 Web 服务...")
    proc = start_server()

    if wait_for_server():
        url = "http://localhost:5050"
        print(f"\n{'='*55}")
        print(f"  ✅ 系统已就绪！")
        print(f"  🌐 访问地址: {url}")
        print(f"  📋 功能: 任务生成 → 自动巡检 → 生成 Word 报告")
        print(f"  🛑 停止: Ctrl+C")
        print(f"{'='*55}\n")
        
        # 延迟1秒后打开浏览器
        def open_browser():
            time.sleep(1)
            try:
                webbrowser.open(url)
            except:
                pass
        threading.Thread(target=open_browser, daemon=True).start()
    else:
        print("⚠ 服务启动异常，请检查端口 5050 是否被占用")

    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\n\n👋 巡检系统已停止")
        proc.terminate()

if __name__ == "__main__":
    main()
