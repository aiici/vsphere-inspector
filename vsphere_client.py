"""
vCenter 真实连接客户端
使用 pyVmomi 库连接 vCenter
"""
import ssl
import time
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
import logging
from threading import Lock
from contextlib import contextmanager

try:
    from pyVmomi import vim, vmodl
    from pyVim.connect import SmartConnect, Disconnect
    PYVMI_AVAILABLE = True
except ImportError:
    PYVMI_AVAILABLE = False
    vim = None
    vmodl = None

from config import vCenterConfig
from logger import get_logger

logger = get_logger(__name__)


@dataclass
class ConnectionPool:
    """连接池"""
    max_connections: int = 5
    timeout: int = 30
    connections: List[Any] = field(default_factory=list)
    lock: Lock = field(default_factory=Lock)
    
    def get_connection(self, config: vCenterConfig) -> Optional[Any]:
        """获取连接"""
        with self.lock:
            if self.connections:
                return self.connections.pop()
            return self._create_connection(config)
    
    def return_connection(self, connection: Any):
        """归还连接"""
        with self.lock:
            if len(self.connections) < self.max_connections:
                self.connections.append(connection)
            else:
                try:
                    Disconnect(connection)
                except Exception as e:
                    logger.warning(f"关闭连接失败: {e}")
    
    def _create_connection(self, config: vCenterConfig) -> Optional[Any]:
        """创建新连接"""
        if not PYVMI_AVAILABLE:
            logger.error("pyVmomi 库未安装，请运行: pip install pyVmomi")
            return None
        
        try:
            ssl_context = None
            if not config.verify_ssl:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            
            si = SmartConnect(
                host=config.host,
                user=config.username,
                pwd=config.password,
                port=config.port,
                sslContext=ssl_context
            )
            
            logger.info(f"成功连接到 vCenter: {config.host}")
            return si
            
        except vmodl.MethodFault as e:
            logger.error(f"vCenter 连接失败: {e.msg}")
            return None
        except Exception as e:
            logger.error(f"连接 vCenter 时发生异常: {e}")
            return None


class vSphereClient:
    """vSphere 客户端"""
    
    def __init__(self, config: vCenterConfig, pool: Optional[ConnectionPool] = None):
        self.config = config
        self.pool = pool or ConnectionPool()
        self._si: Optional[Any] = None
        self._content: Optional[Any] = None
    
    def connect(self) -> bool:
        """连接到 vCenter"""
        if not PYVMI_AVAILABLE:
            logger.error("pyVmomi 库未安装")
            return False
        
        try:
            ssl_context = None
            if not self.config.verify_ssl:
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            
            self._si = SmartConnect(
                host=self.config.host,
                user=self.config.username,
                pwd=self.config.password,
                port=self.config.port,
                sslContext=ssl_context
            )
            
            self._content = self._si.RetrieveContent()
            logger.info(f"成功连接到 vCenter: {self.config.host}")
            return True
            
        except vmodl.MethodFault as e:
            logger.error(f"vCenter 连接失败: {e.msg}")
            return False
        except Exception as e:
            logger.error(f"连接 vCenter 时发生异常: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self._si:
            try:
                Disconnect(self._si)
                logger.info("已断开 vCenter 连接")
            except Exception as e:
                logger.warning(f"断开连接时发生异常: {e}")
            finally:
                self._si = None
                self._content = None
    
    @property
    def si(self):
        """ServiceInstance"""
        return self._si
    
    @property
    def content(self):
        """ServiceContent"""
        return self._content
    
    def get_all_hosts(self) -> List[Any]:
        """获取所有主机"""
        if not self._content:
            return []
        
        try:
            container = self._content.viewManager.CreateContainerView(
                self._content.rootFolder, [vim.HostSystem], True
            )
            hosts = container.view
            container.Destroy()
            return hosts
        except Exception as e:
            logger.error(f"获取主机列表失败: {e}")
            return []
    
    def get_all_vms(self) -> List[Any]:
        """获取所有虚拟机"""
        if not self._content:
            return []
        
        try:
            container = self._content.viewManager.CreateContainerView(
                self._content.rootFolder, [vim.VirtualMachine], True
            )
            vms = container.view
            container.Destroy()
            return vms
        except Exception as e:
            logger.error(f"获取虚拟机列表失败: {e}")
            return []
    
    def get_host_performance_stats(self, host: vim.HostSystem) -> Dict[str, Any]:
        """获取主机性能统计"""
        try:
            # CPU 使用率
            cpu_usage = host.summary.quickStats.overallCpuUsage
            cpu_capacity = host.summary.hardware.cpuMhz * host.summary.hardware.numCpuCores
            cpu_pct = (cpu_usage / cpu_capacity * 100) if cpu_capacity > 0 else 0
            
            # 内存使用率
            mem_usage = host.summary.quickStats.overallMemoryUsage
            mem_capacity = host.summary.hardware.memorySize / (1024 * 1024 * 1024)  # GB
            mem_pct = (mem_usage / mem_capacity * 100) if mem_capacity > 0 else 0
            
            # 存储使用率（数据存储）
            storage_pct = 0
            if host.datastore:
                total_capacity = sum(ds.summary.capacity for ds in host.datastore)
                total_free = sum(ds.summary.freeSpace for ds in host.datastore)
                storage_pct = ((total_capacity - total_free) / total_capacity * 100) if total_capacity > 0 else 0
            
            # VM 数量
            vm_count = len(host.vm)
            
            # ESXi 版本
            esxi_version = host.summary.config.product.version
            
            return {
                'cpu_pct': round(cpu_pct, 2),
                'mem_pct': round(mem_pct, 2),
                'storage_pct': round(storage_pct, 2),
                'vm_count': vm_count,
                'esxi_version': esxi_version
            }
        except Exception as e:
            logger.error(f"获取主机 {host.name} 性能统计失败: {e}")
            return None
    
    def get_datastore_info(self) -> List[Dict[str, Any]]:
        """获取数据存储信息"""
        if not self._content:
            return []
        
        try:
            container = self._content.viewManager.CreateContainerView(
                self._content.rootFolder, [vim.Datastore], True
            )
            datastores = container.view
            container.Destroy()
            
            ds_info = []
            for ds in datastores:
                capacity = ds.summary.capacity
                free = ds.summary.freeSpace
                used_pct = ((capacity - free) / capacity * 100) if capacity > 0 else 0
                
                ds_info.append({
                    'name': ds.name,
                    'capacity_gb': round(capacity / (1024**3), 2),
                    'free_gb': round(free / (1024**3), 2),
                    'used_pct': round(used_pct, 2),
                    'type': ds.summary.type,
                    'accessible': ds.summary.accessible
                })
            
            return ds_info
        except Exception as e:
            logger.error(f"获取数据存储信息失败: {e}")
            return []
    
    def check_snapshots(self) -> List[Dict[str, Any]]:
        """检查快照"""
        vms = self.get_all_vms()
        snapshot_issues = []
        
        for vm in vms:
            try:
                if vm.snapshot:
                    snapshot_tree = vm.snapshot.rootSnapshotList
                    for snapshot in snapshot_tree:
                        depth = self._count_snapshot_depth(snapshot)
                        if depth > 3:
                            snapshot_issues.append({
                                'vm_name': vm.name,
                                'snapshot_name': snapshot.name,
                                'depth': depth,
                                'create_time': snapshot.createTime.strftime('%Y-%m-%d %H:%M:%S'),
                                'size_gb': round(snapshot.sizeGB, 2) if snapshot.sizeGB else 0
                            })
            except Exception as e:
                logger.warning(f"检查虚拟机 {vm.name} 快照失败: {e}")
        
        return snapshot_issues
    
    def _count_snapshot_depth(self, snapshot) -> int:
        """计算快照深度"""
        depth = 1
        if hasattr(snapshot, 'childSnapshotList') and snapshot.childSnapshotList:
            child_depths = [self._count_snapshot_depth(child) for child in snapshot.childSnapshotList]
            depth += max(child_depths) if child_depths else 0
        return depth
    
    def get_host_security_status(self, host: vim.HostSystem) -> Dict[str, Any]:
        """获取主机安全状态"""
        try:
            security_info = {
                'ssh_enabled': False,
                'shell_enabled': False,
                'ntp_configured': False,
                'syslog_configured': False
            }
            
            # SSH 状态
            if host.configManager.serviceSystem:
                services = host.configManager.serviceSystem.serviceInfo.service
                for svc in services:
                    if svc.key == 'TSM-SSH':
                        security_info['ssh_enabled'] = svc.running
                    elif svc.key == 'TSM-Shell':
                        security_info['shell_enabled'] = svc.running
            
            # NTP 配置
            if host.configManager.dateTimeSystem:
                ntp_config = host.configManager.dateTimeSystem.dateTimeInfo.ntpConfig
                security_info['ntp_configured'] = bool(ntp_config and ntp_config.server)
            
            # Syslog 配置
            if host.configManager.advancedOption:
                # advancedOption 是 OptionManager 对象，需要通过 QueryOptions 获取选项
                options = host.configManager.advancedOption.QueryOptions()
                for option in options:
                    if option.key == 'Syslog.global.logHost':
                        security_info['syslog_configured'] = bool(option.value)
                        break
            
            return security_info
        except Exception as e:
            logger.error(f"获取主机 {host.name} 安全状态失败: {e}")
            return {}
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.disconnect()
