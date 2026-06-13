# step2_construction_audit_ver1

## 这是什么

**构造审计子系统**：对 step1 出的 benchmark_ready case 做人审，确保题目本身可靠、无事实错误、不存在 shortcut；为 step3 评测提供"adjudicated benchmark"。

## 关键边界

| 项 | 本子系统职责 | 不在本子系统职责内 |
|---|---|---|
| audit verdict 由谁出 | **人审 + adjudication**——这是 Step 2 唯一对外输出的 verdict | machine（machine 仅做 pre-screening） |
| machine 的角色 | `pre_screening/` 里给候选 case 打 risk / suspicion score,仅决定人审排队优先级 | 出 final verdict、覆盖 reviewer 结论 |
| 关心的对象 | case 本身（finding 是否存在、artifact 是否对位、shortcut 可解率、pilot 一致性） | model prediction / output（那是 step4 的事） |

**与 V007d §3.4 三角困境对齐**：machine 和 automation 仅作为 audit 工具（pre-screening 与抽样），人是 audit verdict 的唯一来源。

## 数据流

```
step1 输出 → audit_sample_manifest.jsonl
        ↓
pre_screening（machine 打 risk score，仅排队）
        ↓
sampling（分层、覆盖性、不确定性优先）
        ↓
reviewer UI → reviewer annotations
        ↓
adjudication（多 reviewer 仲裁）
        ↓
adjudicated_case_manifest.jsonl + corrected_gold.jsonl + reclassification_report.json
        ↓
回流给 step1（case 重构）/ 推送给 step3（评测）
```

## 子目录

| 子目录 | 内容 |
|--------|------|
| `configs/` | audit.yaml（队列、agreement 阈值、抽样比例） |
| `annotation_schemas/` | case-level JSON Schema（finding 实存、artifact 对位、shortcut 标注等） |
| `backend/` | API skeleton（FastAPI 等） |
| `frontend/` | reviewer 页面 |
| `sampling/` | 抽样策略；包含从 step1/audit_preparation/ 迁过来的 `sample_for_audit.py` |
| `pre_screening/` | machine LLM pre-screening，给候选 case 打 risk score；**不出 verdict** |
| `adjudication/` | 多 reviewer 仲裁逻辑 |
| `scripts/` | CLI 入口（`medmtb-cons-audit`），包含 `build_annotation_packet.py` / `import_audit_result.py` |
| `docs/` | 该 step 内部文档 |
| `outputs/` | ❌ gitignore；放 audit_tasks / reviewer_outputs / exports / audit_reports |

## 边界

| 允许 | 禁止 |
|------|------|
| 从 step1 接收 `case_manifest.jsonl` 等做人审 | 直接修改 step1 的输出文件 |
| machine 做 pre-screening 排队 | machine 出 final verdict（必须由人决定） |
| 多 reviewer 标注 + adjudication | 单 reviewer 直接覆盖 gold |
| 写出 `adjudicated_case_manifest.jsonl` 给 step3 | 跨过 adjudication 直接发布 verdict |

## 验收

`outputs/exports/` 下输出：
`adjudicated_case_manifest.jsonl, corrected_gold.jsonl, reclassification_report.json, reviewer_agreement_report.json, pre_screening_log.jsonl`
