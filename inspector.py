"""
vSphere AI 巡检引擎
支持真实 pyVmomi 连接 和 Demo 模拟模式
"""
import json
import time
import random
import threading
import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Callable

# ──────────────────────────────────────────────
#  数据结构
# ──────────────────────────────────────────────

@dataclass
class CheckResult:
    name: str
    category: str
    status: str          # ok / warning / critical
    detail: str
    recommendation: str
    metric: Optional[str] = None
    target: Optional[str] = None   # 受影响对象

@dataclass
class HostInfo:
    name: str
    cpu_pct: float
    mem_pct: float
    store_pct: float
    vm_count: int
    esxi_version: str
    status: str  # ok / warning / critical

@dataclass
class InspectionReport:
    vcenter: str
    start_time: str
    end_time: str
    duration_sec: float
    score: int
    grade: str
    total: int
    ok_count: int
    warning_count: int
    critical_count: int
    hosts: List[HostInfo]
    checks: List[CheckResult]
    findings: List[CheckResult]     # warning+critical only

# ──────────────────────────────────────────────
#  巡检任务定义
# ──────────────────────────────────────────────

TASK_CATALOG = [
    # category, name, priority, desc
    ("计算资源", "主机 CPU 使用率",       "high",   "检查所有 ESXi 主机 CPU 利用率及 Ready 时间"),
    ("计算资源", "内存气球与交换",         "high",   "检测 vmmemctl 气球大小和内存交换活动"),
    ("计算资源", "NUMA 配置优化",         "medium", "评估 NUMA 命中率及跨节点内存访问"),
    ("计算资源", "vCPU/pCPU 超分比",     "medium", "分析虚拟机 CPU 超分配比例"),
    ("存储资源", "数据存储容量",          "high",   "检查剩余空间，精简置备告警"),
    ("存储资源", "存储 I/O 延迟",        "high",   "分析 DAVG/KAVG 延迟指标"),
    ("存储资源", "孤立 VMDK 文件",       "medium", "扫描未关联的磁盘文件"),
    ("存储资源", "快照链深度",           "high",   "检查超过 3 层的快照链"),
    ("存储资源", "精简磁盘超用",         "medium", "精简置备实际用量超过分配检测"),
    ("网络资源", "vDS 上行链路冗余",     "high",   "识别单点故障风险"),
    ("网络资源", "网络包丢失率",         "medium", "droppedTx/Rx 统计分析"),
    ("网络资源", "MTU 一致性",          "low",    "Jumbo Frame 全链路配置验证"),
    ("网络资源", "VLAN 配置合规",       "medium", "检查 VLAN 标记一致性"),
    ("高可用",   "HA 准入控制",         "high",   "故障切换容量及隔离响应评估"),
    ("高可用",   "DRS 负载均衡",        "medium", "集群主机负载分布分析"),
    ("高可用",   "vMotion 兼容性",      "medium", "EVC 模式与 CPU 兼容性检查"),
    ("安全合规", "ESXi 补丁级别",       "high",   "对比最新安全补丁合规状态"),
    ("安全合规", "vCenter 证书有效期",   "high",   "SSL 证书到期时间检查"),
    ("安全合规", "VM Tools 版本",       "medium", "批量检查 VMware Tools 版本"),
    ("安全合规", "NTP 时间同步",        "medium", "所有主机 NTP 配置与同步状态"),
    ("安全合规", "syslog 集中配置",     "medium", "审计日志集中收集配置"),
    ("安全合规", "SSH/Shell 访问",      "high",   "检查主机 SSH 服务启用状态"),
    ("容量规划", "资源池配置",          "low",    "资源池预留/限制配置合理性"),
    ("容量规划", "VM 硬件版本",         "low",    "检查虚拟机硬件版本一致性"),
]

# ──────────────────────────────────────────────
#  模拟巡检执行器（无 vCenter 时使用）
# ──────────────────────────────────────────────

SIMULATED_HOSTS = [
    HostInfo("esxi-01.corp.local", 42.3, 68.1, 55.0, 8,  "8.0.0 build-21203435", "ok"),
    HostInfo("esxi-02.corp.local", 38.7, 72.5, 61.3, 9,  "8.0.0 build-21203435", "ok"),
    HostInfo("esxi-03.corp.local", 51.2, 89.4, 58.7, 12, "8.0.0 build-21203435", "warning"),
    HostInfo("esxi-04.corp.local", 33.8, 65.2, 92.1, 7,  "8.0.1 build-22088125", "critical"),
    HostInfo("esxi-05.corp.local", 67.5, 71.8, 48.3, 11, "7.0.3 build-20842708", "warning"),
    HostInfo("esxi-06.corp.local", 29.1, 58.6, 55.4, 6,  "7.0.3 build-20842708", "ok"),
]

SIMULATED_FINDINGS = [
    # (task_name, status, detail, recommendation, metric, target)
    ("主机 CPU 使用率",   "warning",  "esxi-05 CPU 利用率 67.5%，接近阈值 70%",
     "建议通过 DRS 将部分 VM 迁移至低负载主机（esxi-06 当前仅 29%）",
     "CPU=67.5%", "esxi-05.corp.local"),
    ("内存气球与交换",    "warning",  "esxi-03 气球内存 2.1 GB，内存压力较高",
     "为该主机上的高内存 VM 增加内存分配，或迁移至剩余内存较多的主机",
     "Balloon=2.1GB", "esxi-03.corp.local"),
    ("数据存储容量",      "critical", "DS-SSD-02 剩余容量仅 8%（阈值 20%），存在数据丢失风险",
     "立即清理快照、迁移 VM 或扩容存储，建议 24h 内处理",
     "Free=8%", "DS-SSD-02"),
    ("存储 I/O 延迟",    "warning",  "DS-SSD-02 DAVG 峰值 18.4ms，超过建议阈值 15ms",
     "检查存储控制器负载，配置 Storage I/O Control (SIOC) 策略",
     "DAVG=18.4ms", "DS-SSD-02"),
    ("孤立 VMDK 文件",   "warning",  "发现 7 个孤立 VMDK 文件，共占用 340 GB",
     "确认文件归属后删除，预计可释放 340 GB 存储空间",
     "7 files / 340GB", "DS-NFS-01"),
    ("快照链深度",        "critical", "vm-prod-07 快照链达 6 层，性能严重劣化",
     "立即合并或删除旧快照，保持快照链不超过 3 层，建议完成后做全量备份",
     "Depth=6", "vm-prod-07"),
    ("ESXi 补丁级别",    "critical", "esxi-05、esxi-06 缺少 CVE-2024-22245 安全补丁",
     "通过 vLCM 基线在维护窗口推送补丁，修复认证绕过高危漏洞",
     "Missing: 2 patches", "esxi-05, esxi-06"),
    ("DRS 负载均衡",     "warning",  "esxi-05 负载较集群平均值高出 23%，DRS 评分 3",
     "降低 DRS 迁移阈值至 4 级（激进），或手动触发一次迁移",
     "Imbalance=23%", "Cluster-Prod"),
    ("VM Tools 版本",    "warning",  "11 个 VM 的 VMware Tools 版本低于当前推荐版本",
     "在业务低峰期通过 vCenter 批量更新 Tools，建议设置自动更新策略",
     "Outdated=11 VMs", "多台虚拟机"),
    ("SSH/Shell 访问",   "warning",  "esxi-03、esxi-04 SSH 服务处于启用状态",
     "关闭不必要的 SSH 访问，通过 Host Profile 统一管理安全基线",
     "SSH=Enabled", "esxi-03, esxi-04"),
    ("syslog 集中配置",  "warning",  "esxi-01、esxi-02、esxi-05 未配置集中 syslog 服务器",
     "统一配置 syslog.global.logHost 指向日志服务器，满足等保审计要求",
     "Unconfigured=3", "esxi-01, esxi-02, esxi-05"),
]


class MockInspector:
    """模拟巡检器 - 无需真实 vCenter"""

    def __init__(self, selected_tasks: List[str], progress_cb: Callable):
        self.selected = selected_tasks
        self.progress_cb = progress_cb
        self._stop = threading.Event()

    def stop(self):
        self._stop.set()

    def run(self) -> InspectionReport:
        start = time.time()
        start_dt = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        checks: List[CheckResult] = []
        finding_map = {f[0]: f for f in SIMULATED_FINDINGS}

        for i, task_name in enumerate(self.selected):
            if self._stop.is_set():
                break

            self.progress_cb({
                "step": i,
                "total": len(self.selected),
                "current_task": task_name,
                "status": "running",
                "log": f"[{datetime.datetime.now().strftime('%H:%M:%S')}] 正在检查：{task_name}"
            })

            # 模拟耗时
            delay = 0.6 + random.uniform(0, 0.5)
            for _ in range(int(delay * 10)):
                if self._stop.is_set():
                    break
                time.sleep(0.1)

            # 查找该任务的模拟结果
            cat = next((t[0] for t in TASK_CATALOG if t[1] == task_name), "其他")
            if task_name in finding_map:
                f = finding_map[task_name]
                result = CheckResult(
                    name=task_name, category=cat,
                    status=f[1], detail=f[2],
                    recommendation=f[3], metric=f[4], target=f[5]
                )
            else:
                result = CheckResult(
                    name=task_name, category=cat,
                    status="ok",
                    detail="检查通过，未发现异常",
                    recommendation="无需操作",
                    metric=None, target=None
                )
            checks.append(result)

            status_cn = {"ok": "✓ 正常", "warning": "⚠ 警告", "critical": "✗ 异常"}[result.status]
            self.progress_cb({
                "step": i + 1,
                "total": len(self.selected),
                "current_task": task_name,
                "status": "running",
                "log": f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {status_cn} {task_name}：{result.detail[:40]}"
            })

        end_dt = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        duration = round(time.time() - start, 1)

        ok_count  = sum(1 for c in checks if c.status == "ok")
        warn_count = sum(1 for c in checks if c.status == "warning")
        crit_count = sum(1 for c in checks if c.status == "critical")
        findings = [c for c in checks if c.status != "ok"]

        # 评分：满分 100，每个 critical -15，每个 warning -5
        score = max(0, 100 - crit_count * 15 - warn_count * 5)
        grade = "优秀" if score >= 90 else "良好" if score >= 75 else "一般" if score >= 60 else "需立即关注"

        self.progress_cb({
            "step": len(self.selected),
            "total": len(self.selected),
            "current_task": "",
            "status": "done",
            "log": f"[{datetime.datetime.now().strftime('%H:%M:%S')}] 巡检完成，评分 {score} 分（{grade}）"
        })

        return InspectionReport(
            vcenter="vcenter.corp.local (Demo)",
            start_time=start_dt,
            end_time=end_dt,
            duration_sec=duration,
            score=score,
            grade=grade,
            total=len(checks),
            ok_count=ok_count,
            warning_count=warn_count,
            critical_count=crit_count,
            hosts=SIMULATED_HOSTS,
            checks=checks,
            findings=findings,
        )
