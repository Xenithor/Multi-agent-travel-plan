from langgraph.graph import END, START, StateGraph

from src.llm import llm, llm_retry
from src.schemas import (
    BudgetAdvice,
    BudgetCheck,
    FinalPlan,
    FinalText,
    Itinerary,
    TravelState,
)

MAX_ROUNDS = 2


def planner(state: TravelState) -> dict:
    req = state["request"]
    check = state.get("budget_check")
    rules = (
        "要求：\n"
        f"1. days 列表必须正好 {req.days} 项，每项只写当天的安排；不要添加备注、总结或任何额外项\n"
        "2. cost_items 必须覆盖住宿、餐饮、当地交通、门票、往返大交通五类，不要遗漏\n"
    )
    if check and check.over_budget:
        prev = "\n".join(state["itinerary"].days)
        prompt = (
            f"为{req.destination}规划一份 {req.days} 天的短途旅行行程。\n"
            f"偏好：{req.preferences}\n"
            f"预算上限：{req.budget} 元\n\n"
            f"上一轮行程：\n{prev}\n\n"
            f"上一轮方案总额 {check.total_cost} 元，已超支。\n"
            f"偏高项：{check.overage_items}\n"
            f"调整建议：{check.suggestions}\n\n"
            f"{rules}"
            f"3. 必须按调整建议实质性压缩花费，总额必须低于 {req.budget} 元\n"
        )
        itinerary = llm_retry.with_structured_output(Itinerary).invoke(prompt)
    else:
        prompt = (
            f"为{req.destination}规划一份 {req.days} 天的短途旅行行程。\n"
            f"偏好：{req.preferences}\n"
            "请按当地真实消费水平估算花费。\n"
            f"{rules}"
        )
        itinerary = llm.with_structured_output(Itinerary).invoke(prompt)
    return {"itinerary": itinerary}


def budget_checker(state: TravelState) -> dict:
    req, it = state["request"], state["itinerary"]
    total = sum(i.amount for i in it.cost_items)
    over = total > req.budget
    detail = "\n".join(f"- {i.item}：{i.amount} 元" for i in it.cost_items)
    prompt = (
        f"旅行预算 {req.budget} 元，方案实际花费 {total} 元，"
        f"{'已超支' if over else '未超支'}。\n"
        f"花费明细：\n{detail}\n"
        "请指出偏高或建议调整的花费项，并给出具体调整建议。"
    )
    advice = llm.with_structured_output(BudgetAdvice).invoke(prompt)
    return {
        "budget_check": BudgetCheck(
            total_cost=total,
            over_budget=over,
            overage_items=advice.overage_items,
            suggestions=advice.suggestions,
        ),
        "attempts": state.get("attempts", 0) + 1,
    }


def polisher(state: TravelState) -> dict:
    req, it, check = state["request"], state["itinerary"], state["budget_check"]
    days_text = "\n".join(it.days)
    prompt = (
        f"目的地：{req.destination}，{req.days} 天，预算 {req.budget} 元\n\n"
        f"初步行程：\n{days_text}\n\n"
        f"预算审核：总额 {check.total_cost} 元，"
        f"{'已超支' if check.over_budget else '未超支'}\n"
        f"偏高项：{check.overage_items}\n"
        f"调整建议：{check.suggestions}\n\n"
        "请根据预算审核意见修改行程，输出一份友好的最终旅行计划。"
        + ("若已尽力压缩仍超支，请明确说明并给出取舍建议。" if check.over_budget else "")
    )
    text = llm.with_structured_output(FinalText).invoke(prompt)
    return {
        "final_plan": FinalPlan(
            title=text.title,
            plan=text.plan,
            total_cost=check.total_cost,
        )
    }


builder = StateGraph(TravelState)

builder.add_node("planner", planner)
builder.add_node("budget_checker", budget_checker)
builder.add_node("polisher", polisher)

def route_after_check(state: TravelState) -> str:
    if state["budget_check"].over_budget and state["attempts"] < MAX_ROUNDS:
        return "planner"
    return "polisher"


builder.add_edge(START, "planner")
builder.add_edge("planner", "budget_checker")
builder.add_conditional_edges(
    "budget_checker",
    route_after_check,
    {"planner": "planner", "polisher": "polisher"},
)
builder.add_edge("polisher", END)

graph = builder.compile()
