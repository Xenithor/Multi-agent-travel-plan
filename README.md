# 多智能体短途旅行规划

用户给出目的地、天数、预算、偏好，三个分工不同的 Agent 依次协作、互相校验，输出一份可行的旅行方案。

| Agent | 职责 |
|---|---|
| 行程规划 | 按目的地与偏好生成每日行程 + 花费明细 |
| 预算审核 | 核对花费、判超支、标记偏高项、给调整建议 |
| 汇总润色 | 按审核意见改写，输出友好版方案 |

框架：LangGraph（StateGraph）+ DeepSeek。

## 架构

```text
                    ┌─────────────────────────┐
                    │ 超支 且 attempts < 2     │
                    ▼                         │
START → planner → budget_checker ─────────────┤
                                              │ 未超支 或 已达上限
                                              ▼
                                          polisher → END
```

审核不通过时带着偏高项和调整建议回退给 `planner` 重做，最多 2 轮。

## 核心设计

**1. 账与意见分离**

`total_cost` 和 `over_budget` 由 Python 计算，LLM 只产出 `overage_items` 和 `suggestions`。金额从求和到最终输出只有一个来源，模型碰不到数字。

```python
total = sum(i.amount for i in it.cost_items)
over = total > req.budget
```

为此用 `BudgetAdvice` / `FinalText` 两个中间模型隔离 LLM 应填的字段，避免结构化输出时模型覆盖金额。

**2. 首轮不给预算**

`planner` 首轮只知道目的地、天数、偏好，按真实消费水平估算。预算只交给 `budget_checker` 判断。实测发现只要告诉模型预算，它就会把花费凑到刚好等于预算，审核永远发现不了问题。

重做时才把预算和审核意见一起给它。

**3. 回退循环 + 上限**

`MAX_ROUNDS = 2` 防止无限踢皮球。重做用 `temperature=0.7`（首轮 `0`），避免温度为 0 时反复生成同一方案。

## 实测数据

杭州 3 天，自然风光 + 美食：

| 预算 | 首轮总额 | 最终总额 | 轮次 | 说明 |
|---|---|---|---|---|
| 3000 | 2670 | 2670 | 1 | 首轮即通过 |
| 2000 | 2670 | 1910 | 2 | 偏高三项压缩，其余不动 |
| 800 | 2670 | 690 | 2 | 偏高四项全部压缩 |
| 300 | 2670 | 250 | 2 | 改为青旅、硬座、免费景点 |

口径校验全程成立：`sum(cost_items) == total_cost == final_plan.total_cost`。

## 快速开始

```bash
pip install -r requirements.txt
cp .env.example .env      # 填入 DEEPSEEK_API_KEY
```

命令行：

```bash
python -m src.main --demo          # 跑内置用例
python -m src.main                 # 交互模式，输入 /exit 退出
```

HTTP 接口：

```bash
uvicorn src.api:app --reload --port 8000
```

```bash
curl -X POST http://localhost:8000/plan \
  -H "Content-Type: application/json" \
  -d '{"destination":"杭州","days":3,"budget":2000,"preferences":"自然风光+美食"}'
```

接口文档在 `http://localhost:8000/docs`。

## 项目结构

```text
├── src/
│   ├── llm.py        模型连接，首轮与重试两个实例共享连接池
│   ├── schemas.py    数据契约，8 个 Pydantic 模型
│   ├── nodes.py      三个节点 + 条件边 + 图组装
│   ├── main.py       CLI 入口
│   └── api.py        FastAPI 入口
├── tests/
│   └── test_graph.py 条件边四分支 + 求和口径
├── docs/
│   └── 计划书.md      初始设计稿
└── requirements.txt
```

## 测试

```bash
pytest -v
```

5 个单元测试，不调用 LLM，0.8 秒完成。覆盖条件边四个分支（超支未达上限、已达上限、超过上限、未超支）和花费求和口径。

## 已知限制

- `cost_items` 的金额是 LLM 估算值，不是查询到的真实价格
- 交互模式未做天数、预算的范围校验
- 端点为同步实现，并发上限受线程池限制
