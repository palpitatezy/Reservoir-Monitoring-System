# Reservoir-Monitoring-System
水库水位监测系统
# 水库水位监测系统 - 第一周开发存档

## 项目简介
本项目旨在开发一套高效的水库水位实时监测系统，本周已完成核心感知驱动层的搭建。

## 代码框架定义
- **monitor_worker.py**：核心后台驱动程序。
- **MonitorWorker (Class)**：继承自 QThread，实现多线程异步监听。
- **read_incremental_data()**：基于文件指针偏移（Offset）的增量采集算法，大幅优化 I/O 性能。
- **check_alert_status()**：状态判定接口（40.0m 预警 / 45.0m 报警）。

## 运行环境
- Python 3.12+
- 依赖库：PyQt5, watchdog
