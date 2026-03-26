"""
vSphere AI 巡检系统 - Flask 后端
"""
import json
import os
import subprocess
import tempfile
import threading
import time
import datetime
from flask import Flask, jsonify, request, send_file, send_from_directory
from inspector import MockInspector, TASK_CATALOG, InspectionReport
from dataclasses import asdict

app = Flask(__name__, static_folder='static', static_url_path='')

# ─── 全局状态 ─────────────────────────────────
state = {
    "status":    "idle",        # idle / running / paused / done / error
    "progress":  0,
    "total":     0,
    "current":   "",
    "logs":      [],
    "report":    None,
    "report_path": None,
    "start_time": None,
}
state_lock = threading.Lock()
inspector_ref = [None]

# ─── 工具 ────────────────────────────────────
def update_state(**kwargs):
    with state_lock:
        state.update(kwargs)

def progress_cb(info):
    with state_lock:
        state["progress"] = info["step"]
        state["total"]    = info["total"]
        state["current"]  = info.get("current_task", "")
        if "log" in info:
            state["logs"].append(info["log"])
            if len(state["logs"]) > 200:
                state["logs"] = state["logs"][-200:]
        if info.get("status") == "done":
            state["status"] = "done"

# ─── API ──────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/tasks")
def get_tasks():
    preset = request.args.get("preset", "full")
    filter_map = {
        "full":     None,
        "perf":     ["计算资源", "存储资源", "网络资源"],
        "security": ["安全合规"],
        "network":  ["网络资源", "高可用"],
        "capacity": ["容量规划", "存储资源"],
    }
    cats = filter_map.get(preset)
    tasks = []
    for cat, name, prio, desc in TASK_CATALOG:
        if cats is None or cat in cats:
            tasks.append({"category": cat, "name": name, "priority": prio, "desc": desc})
    return jsonify(tasks)

@app.route("/api/start", methods=["POST"])
def start_inspection():
    data = request.json or {}
    selected = data.get("tasks", [t[1] for t in TASK_CATALOG])

    with state_lock:
        if state["status"] == "running":
            return jsonify({"error": "巡检已在运行"}), 400
        state.update({
            "status": "running",
            "progress": 0,
            "total": len(selected),
            "current": "",
            "logs": [f"[{datetime.datetime.now().strftime('%H:%M:%S')}] 巡检系统启动，共 {len(selected)} 项任务"],
            "report": None,
            "report_path": None,
            "start_time": time.time(),
        })

    def run():
        insp = MockInspector(selected, progress_cb)
        inspector_ref[0] = insp
        try:
            report = insp.run()
            report_dict = asdict(report)
            with state_lock:
                state["report"] = report_dict
            # 生成 Word 报告
            generate_word(report_dict)
        except Exception as e:
            update_state(status="error", current=str(e))

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return jsonify({"ok": True})

@app.route("/api/stop", methods=["POST"])
def stop_inspection():
    if inspector_ref[0]:
        inspector_ref[0].stop()
    update_state(status="idle")
    return jsonify({"ok": True})

@app.route("/api/status")
def get_status():
    with state_lock:
        pct = round(state["progress"] / state["total"] * 100) if state["total"] else 0
        elapsed = round(time.time() - state["start_time"], 1) if state["start_time"] else 0
        return jsonify({
            "status":   state["status"],
            "progress": state["progress"],
            "total":    state["total"],
            "percent":  pct,
            "current":  state["current"],
            "logs":     state["logs"][-30:],
            "has_report": state["report"] is not None,
            "report_path": state["report_path"],
            "elapsed": elapsed,
        })

@app.route("/api/report")
def get_report():
    with state_lock:
        if state["report"] is None:
            return jsonify({"error": "报告未生成"}), 404
        return jsonify(state["report"])

@app.route("/api/download")
def download_report():
    with state_lock:
        path = state["report_path"]
    if not path or not os.path.exists(path):
        return jsonify({"error": "报告文件不存在"}), 404
    return send_file(path, as_attachment=True,
                     download_name=f"vSphere巡检报告_{datetime.date.today()}.docx",
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

def generate_word(report_dict):
    try:
        # 获取项目根目录
        project_dir = os.path.dirname(os.path.abspath(__file__))
        reports_dir = os.path.join(project_dir, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        json_path = os.path.join(reports_dir, f"report_{ts}.json")
        docx_path = os.path.join(reports_dir, f"report_{ts}.docx")
        script_path = os.path.join(project_dir, "gen_report.js")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_dict, f, ensure_ascii=False, default=str)

        result = subprocess.run(
            ["node", script_path, json_path, docx_path],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and os.path.exists(docx_path):
            update_state(report_path=docx_path)
            with state_lock:
                state["logs"].append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] ✓ Word 报告已生成，可下载")
        else:
            err = result.stderr[:200] if result.stderr else "未知错误"
            with state_lock:
                state["logs"].append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] ⚠ 报告生成失败：{err}")
    except Exception as e:
        with state_lock:
            state["logs"].append(f"报告生成异常：{e}")

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  vSphere AI 巡检系统 已启动")
    print("  访问地址: http://localhost:5050")
    print("="*55 + "\n")
    app.run(host="0.0.0.0", port=5050, debug=False, threaded=True)
