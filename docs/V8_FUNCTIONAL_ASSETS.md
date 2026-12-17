# V8 功能资产清单

扫描范围：`F:\ai学生\V6`

## 启动入口

- `ai学生V8.py`：V8 桌面启动入口。
- `ai学生V8_单文件.py`：自包含源码。
- `ai_student/__main__.py`：CLI 入口。

## 学生与状态

- `ai_student/student/state.py`：UnifiedStudentState。
- `ai_student/student/knowledge.py`：知识状态投影和复习调度。
- `ai_student/student/models.py`：学生和状态记录。
- `ai_student/student/v5_adapter.py`：V5 状态兼容。

## 轨迹与证据

- `ai_student/trajectory/events.py`：学习事件、状态转移、状态快照。
- `ai_student/trajectory/assessments.py`：学习评估。
- `ai_student/services/state_engine.py`：统一状态更新入口。
- `ai_student/services/trajectory.py`：轨迹查询、还原和比较。
- `ai_student/services/learning_service.py`：手动学习记录。
- `ai_student/services/planner.py`：规则学习规划器。

## 存储

- `ai_student/storage/database.py`：SQLite v3 数据层。
- `ai_student/storage/schema.sql`：表结构。

## 分析与 AI

- `ai_student/analytics/engine.py`：学习分析。
- `ai_student/analytics/report.py`：离线报告。
- `ai_student/intelligence/mentor.py`：AI 导师和 Provider。

## 导入与多模态

- `ai_student/importers/content_input.py`：教材、课件、视频统一输入。
- `ai_student/importers/multimodal.py`：多模态数据集导入。
- `ai_student/importers/legacy_vault.py`：V5 数据仓库导入。

## 实验与兼容

- `ai_student/experiments/uniform_acceleration.py`：三学生实验。
- `ai_student/integration/legacy_bridge.py`：V5/V6 影子同步。
- `ai_student_legacy.py`：V5 兼容内核。

## UI

- `ai_student/ui/v7_dashboard.py`：V8 深色驾驶舱。
- `ai_student/ui/workbench.py`：V6 智能工作台。
- `ai_student/ui/v6_app.py`：V6 扩展窗口。

## 测试与工具

- `tests/test_v5_architecture.py`
- `tests/test_v6_data_foundation.py`
- `tests/test_v6_intelligence.py`
- `tests/test_v6_1_core.py`
- `tests/test_v6_1_quality.py`
- `tests/test_v7_1a_consistency.py`
- `tools/build_single_file.py`

当前基线：44/44 自动化测试通过；V5 兼容内核 24/24 自检通过。
