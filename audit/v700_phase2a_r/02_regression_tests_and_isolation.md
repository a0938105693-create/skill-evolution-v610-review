# Phase 2A-R 交付物 2：永久回归测试与冻结隔离验证报告

| 验证项 | 运行环境 | 实测结果 | 判定 |
|---|---|---|---|
| `test_phase2a_r_regression.py`（Bug R1/R2 + R1/R2/R3 + CT25/CT28/6104387_2） | SW Python 3.10 | **23/23 PASS** | **PASS** |
| `test_phase2a_r_regression.py` | AW Python 3.11 | **23/23 PASS** | **PASS** |
| `test_phase2a_compiler_unit.py`（Phase 2A 原 12 项单测） | SW Python 3.10 | **12/12 PASS** | **PASS** |
| `run_phase1_verification.py`（Phase 1A–1E + Probe 1–8） | SW Python 3.10 | **100% PASS (0 regressions)** | **PASS** |
| `test_phase1f_b_scope_algebra_properties.py`（2,400 组范围代数属性） | SW Python 3.10 | **2,400/2,400 PASS (0 regressions)** | **PASS** |
| 冻结数据集 SHA-256 核验（`200-events` & `30-tasks`） | — | `4eb79456...` & `509082b1...` 逐字节匹配 | **PASS** |
| `v610-baseline-frozen` 只读保护（`code/ experiments/ method_originals/ docs/`） | Git diff | **0 lines changed** | **PASS** |
| `audit/v700_phase2a/` 历史结果完整性保护 | Git diff | **0 lines changed** | **PASS** |
