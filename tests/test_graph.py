from src.nodes import MAX_ROUNDS, route_after_check
from src.schemas import BudgetCheck, CostItem, Itinerary

OVER = BudgetCheck(
    total_cost=500.0,
    over_budget=True,
    overage_items=["住宿"],
    suggestions="换青旅",
)
OK = BudgetCheck(
    total_cost=100.0,
    over_budget=False,
    overage_items=[],
    suggestions="",
)


def test_超支且未达上限_回退重做():
    assert route_after_check({"budget_check": OVER, "attempts": 1}) == "planner"


def test_超支但已达上限_停止回退():
    assert route_after_check({"budget_check": OVER, "attempts": MAX_ROUNDS}) == "polisher"


def test_超支且超过上限_停止回退():
    assert route_after_check({"budget_check": OVER, "attempts": MAX_ROUNDS + 1}) == "polisher"


def test_未超支_直接通过():
    assert route_after_check({"budget_check": OK, "attempts": 1}) == "polisher"


def test_花费明细可精确求和():
    it = Itinerary(
        days=["第一天：西湖环湖", "第二天：灵隐寺"],
        cost_items=[
            CostItem(item="住宿", amount=300.0),
            CostItem(item="餐饮", amount=200.0),
        ],
    )
    assert sum(i.amount for i in it.cost_items) == 500.0
