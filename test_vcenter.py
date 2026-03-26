#!/usr/bin/env python3
"""
测试 vCenter 连接
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import ConfigManager, vCenterConfig, AppConfig
from vsphere_client import vSphereClient

# 加载配置
app_config = AppConfig.load()
config_manager = ConfigManager(app_config)

# 加载 vCenter 配置
vcenter_config = config_manager.load_vcenter_config()

if not vcenter_config:
    print("❌ 未找到 vCenter 配置文件")
    sys.exit(1)

print("=" * 60)
print("vCenter 连接测试")
print("=" * 60)
print(f"主机: {vcenter_config.host}:{vcenter_config.port}")
print(f"用户: {vcenter_config.username}")
print(f"SSL 验证: {vcenter_config.verify_ssl}")
print()

# 尝试连接
try:
    client = vSphereClient(vcenter_config)
    print("正在连接到 vCenter...")

    if client.connect():
        print("✅ 成功连接到 vCenter!")

        # 获取主机列表
        print("\n正在获取主机列表...")
        hosts = client.get_all_hosts()
        print(f"✅ 找到 {len(hosts)} 台主机:")
        for host in hosts:
            print(f"  - {host.name}")

        # 获取虚拟机列表
        print(f"\n正在获取虚拟机列表...")
        vms = client.get_all_vms()
        print(f"✅ 找到 {len(vms)} 台虚拟机")

        # 获取数据存储信息
        print(f"\n正在获取数据存储信息...")
        datastores = client.get_datastore_info()
        print(f"✅ 找到 {len(datastores)} 个数据存储:")
        for ds in datastores[:5]:  # 只显示前5个
            print(f"  - {ds['name']}: {ds['used_pct']:.1f}% 使用率")

        client.disconnect()
        print("\n" + "=" * 60)
        print("✅ 测试完成！vCenter 连接正常")
        print("=" * 60)
    else:
        print("❌ 连接失败，请检查配置")
        sys.exit(1)

except Exception as e:
    print(f"❌ 发生错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
