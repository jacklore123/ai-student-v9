# AI学生 V9

基于 V8 的渐进式升级版本。保留原核心算法、数据库和旧版工作台，换成浅色现代学习工作台。

## 启动

```powershell
cd "F:\ai学生\V9"
python ai学生V9.py
```

经典 V5 工作台通过左侧“经典工作台”按钮打开。

## 命令行

```powershell
python ai学生V9.py --data status
python ai学生V9.py --selftest
python -m unittest discover -s tests -v
```

## 依赖

```powershell
pip install -r requirements.txt
```

数据库默认位置：`F:\ai学生\V9\数据\v6\typlore.db`

## 数据原则

- real：真实采集
- simulated：程序模拟
- inferred：模型推断
- self_reported：学生自述

模拟数据不会冒充真实学习效果。
