"""Phase 1E 单元测试与全部 8 项永久回归探针汇总验收（Probe 1–8 + SW/AW 适配器修复）。"""
from __future__ import annotations

from typing import Any, Dict

from v700_clean.envs.aw_env import AppWorldEnvAdapterV7, extract_python_code_strict, guard_complete_task_ast
from v700_clean.envs.sw_env import ScienceWorldEnvAdapterV7
from v700_clean.tests.test_phase1c_scope_algebra_and_matching import (
    test_1c_probe1_no_same_type_over_subsumption,
    test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked,
)
from v700_clean.tests.test_phase1d_workflow_ir_and_security import (
    test_1d_probe2_safe_parameterization,
    test_1d_probe3_strict_workflow_parser_no_silent_downgrade,
    test_1d_probe4_infoflow_and_infinite_loop_hard_reject,
    test_1d_probe5_range_hardcoding_and_matcher_integration,
)


def test_1e_probe7_aw_ast_guard_and_strict_extract() -> None:
    """永久回归 Probe 7：AST 级非末阶段 `complete_task` 护栏在 if/else/多行块中均保持 100% 合法 Python 语法！"""
    aw = AppWorldEnvAdapterV7(task_id="dummy_task")

    # 1. 原 Probe 7 触发 IndentationError 的 if 块场景
    code_if = "if ok:\n    apis.supervisor.complete_task()\nprint(1)"
    cleaned, warn = aw.guard_non_final_stage_action(code_if)
    assert warn and "STAGE PROTOCOL" in warn, warn
    assert "complete_task(" not in cleaned, cleaned
    import ast
    tree = ast.parse(cleaned, mode="exec")
    assert not any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "complete_task"
        for n in ast.walk(tree)
    ), cleaned
    compile(cleaned, "<probe7_if>", "exec")  # 必须零 SyntaxError / IndentationError！

    # 2. 多行带参 complete_task 调用
    code_multi = "if done:\n    apis.supervisor.complete_task(\n        answer=42\n    )\nelse:\n    x = 1"
    cleaned2, warn2 = guard_complete_task_ast(code_multi)
    assert warn2 and "complete_task(" not in cleaned2
    compile(cleaned2, "<probe7_multi>", "exec")

    # 3. 合法文档查询不得误伤！
    doc_code = "print(apis.api_docs.show_api_doc(app_name='supervisor', api_name='complete_task'))"
    cleaned3, warn3 = aw.guard_non_final_stage_action(doc_code)
    assert warn3 == "" and cleaned3 == doc_code, (cleaned3, warn3)

    # 4. 严格代码提取：拒绝纯自然语言文本
    assert extract_python_code_strict("I will now search for all alarms.") is None
    assert extract_python_code_strict("```python\nx = 1 + 2\nprint(x)\n```") == "x = 1 + 2\nprint(x)"

    # 5. AW 前缀压缩剔除报错步与纯文档查询步
    acts = [
        "print(apis.api_docs.show_api_doc(app_name='phone', api_name='show_alarms'))",
        "print(bad_var)",
        "alarms = apis.phone.show_alarms(page_index=0)",
    ]
    obs = [
        '{"app_name": "phone", "api_name": "show_alarms"}',
        "Execution failed. Traceback (most recent call last): NameError: name 'bad_var' is not defined",
        '[{"alarm_id": 409}]',
    ]
    compacted = aw.compact_replay_actions(acts, obs)
    assert compacted == ["alarms = apis.phone.show_alarms(page_index=0)"], compacted

    # 6. AW 软错误 JSON 检测 & 记忆脱敏
    assert aw.is_error_observation('{"status_code": 401, "error": "Unauthorized"}') is True
    clean_mem = aw.sanitize_for_memory("The Venmo password for the supervisor account is `]^JbJnD`.")
    assert "]^JbJnD" not in clean_mem
    print("PASS test_1e_probe7_aw_ast_guard_and_strict_extract (Probe 7 FIXED)")


def test_1e_probe8_sw_error_detection_and_syntax_fix() -> None:
    """永久回归 Probe 8：SW 完整报错观测识别 + 修正“容器全开”事实矛盾 + 补齐 focus 负分终止契约！"""
    sw = ScienceWorldEnvAdapterV7(task_name="task-4-grow-fruit", variation_idx=53)
    assert sw.env_domain_name == "scienceworld"

    # 1. 原 Probe 8 全部 3 条高频失败反馈必须识别为 True
    error_msgs = [
        "The bee hive is not something that can be activated.",
        "That can't be moved there.",
        "Connections must specify specific points of contact on polarized electrical components (e.g. anode, cathode).",
        "No known action matches that input.",
        "It's not clear how to get there.",
    ]
    for msg in error_msgs:
        assert sw.is_error_observation(msg) is True, f"Probe 8 regression on: {msg!r}"

    # 正常成功观测不得误判为报错
    for ok_msg in [
        "You move the unknown substance M to the blue box.",
        "You teleport to the kitchen.",
        "You focus on the thermometer.",
    ]:
        assert sw.is_error_observation(ok_msg) is False, f"False positive error on: {ok_msg!r}"

    # 2. 前缀压缩剔除 Probe 8 报错步但保留有效歧义对
    comp = sw.compact_replay_actions(
        ["teleport to workshop", "activate bee hive", "pick up pot", "0", "connect x to battery", "focus on metal pot"],
        [
            "You teleport to the workshop.",
            "The bee hive is not something that can be activated.",
            "Ambiguous request: Please select 0 or 1",
            "You move the metal pot to the inventory.",
            "Connections must specify specific points of contact on polarized electrical components.",
            "You focus on the metal pot.",
        ],
    )
    assert comp == ["teleport to workshop", "pick up pot", "0", "focus on metal pot"], comp

    # 3. 官方语法修正校验：去除“All containers in the environment have already been opened”，并含 focus 负分惩罚说明
    guide = sw.syntax_guide()
    assert "All containers in the environment have already been opened" not in guide
    assert "negative penalty" in guide and "inventory" in guide
    print("PASS test_1e_probe8_sw_error_detection_and_syntax_fix (Probe 8 FIXED)")


def run_all_probes_1_to_8() -> Dict[str, Any]:
    """永久回归门禁：一次性复验全部 Probe 1–8。"""
    test_1c_probe1_no_same_type_over_subsumption()
    test_1d_probe2_safe_parameterization()
    test_1d_probe3_strict_workflow_parser_no_silent_downgrade()
    test_1d_probe4_infoflow_and_infinite_loop_hard_reject()
    test_1d_probe5_range_hardcoding_and_matcher_integration()
    test_1c_probe6_bottom_up_l0_before_l1_and_legacy_blocked()
    test_1e_probe7_aw_ast_guard_and_strict_extract()
    test_1e_probe8_sw_error_detection_and_syntax_fix()
    print("ALL 8 PERMANENT REGRESSION PROBES (Probe 1-8) PASSED (8/8)!")
    return {"probes_passed": 8, "probes_total": 8}


if __name__ == "__main__":
    run_all_probes_1_to_8()
