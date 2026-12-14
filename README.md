# CLDAE-MHS 多 Agent 筛查协作台 · 本地 Web 演示

基于论文第五章功能模块设计的 **本地 Web 多 Agent 协作台**，用三个具名 Agent 编排情绪辅助筛查流程：情绪识别 → 风险评估 → 报告生成。仍以浏览器访问，**不能替代临床诊断**。

## 产品编排

一次筛查 = 一次 **Run**，串行协作：

```
筛查编排 Run → 情绪识别 Agent → 风险评估 Agent → 报告生成 Agent
```

| 分组 | 模块 | 说明 |
|------|------|------|
| 运行中心 | 运行总览 | KPI、近期 Run、风险分布 |
| 运行中心 | 筛查运行 | 初筛/复筛/随访 Run；详情为协作轨迹 + 情绪可视化 |
| Agent 协作 | Agent 目录 | 三 Agent 职责、输入输出、跳转入口 |
| Agent 协作 | 情绪识别 Agent | 运行记录 + 概率时序/分布/置信度图表（论文插图） |
| Agent 协作 | 风险评估 Agent | 决策记录、三色风险 |
| Agent 协作 | 报告生成 Agent | 产出物查看 |
| 上下文与工具 | 来访者 | Run 主体上下文 |
| 上下文与工具 | 感知设备 | 情绪 Agent 的 EEG 采集工具 |
| 上下文与工具 | 模型能力 | 情绪 Agent 的 CLDAE 能力包 |
| 策略与治理 | 策略配置 | 阈值、免责声明、账号 |

## 环境要求

- Python 3.8+
- 无需 Node.js，无需 Docker，无需联网（CDN 仅用于 Bootstrap 样式，离线时可改本地静态文件）

## 快速启动

```bash
cd /Users/bytedance/Desktop/cldae-mhs-admin

# 1. 创建虚拟环境（推荐）
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务
python3 run.py
```

浏览器访问：**http://127.0.0.1:5000**

## 演示账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| counselor | counselor123 | 咨询师 |
| viewer | viewer123 | 只读 |

## 演示数据

首次启动自动创建 SQLite 数据库 `data/cldae_mhs.db` 并写入演示数据：

- 5 名来访者
- 多条筛查运行、情绪识别记录
- 健康评估与筛查报告
- 3 台 EEG 设备、2 套 CLDAE 模型配置

## 重置数据库

删除数据库文件后重启即可重新初始化：

```bash
rm -f data/cldae_mhs.db
python3 run.py
```

## 项目结构

```
cldae-mhs-admin/
├── run.py              # 启动入口
├── requirements.txt
├── data/               # SQLite 数据库（运行后生成）
└── app/
    ├── __init__.py     # 应用工厂
    ├── models.py       # 数据模型
    ├── routes.py       # 路由与业务逻辑
    ├── seed.py         # 演示数据初始化
    ├── templates/      # 页面模板（含 agents/）
    └── static/         # 样式与情绪图表脚本
```

## 情绪时序可视化（论文插图）

在 **筛查运行 · 协作轨迹** 或 **情绪识别 Agent**（选择 Run）页面可查看：

1. 三分类概率时序曲线（感动 / 愤怒 / 紧张）
2. 会话情绪类别分布饼图
3. 识别置信度时序（散点颜色=预测类别）
4. 预测标签色带序列

首次演示建议重置库以加载更平滑的示例曲线（李明初筛会话）：

```bash
rm -f data/cldae_mhs.db
python3 run.py
```

## 后续扩展建议

- 对接真实 Emotiv SDK 与 CLDAE PyTorch 推理
- 增加 PDF 报告导出
- 增加角色权限控制（只读用户禁止编辑）
- 将 Bootstrap CDN 替换为本地静态资源以完全离线运行
- 将演示编排升级为可观测的异步 Agent 运行轨迹
