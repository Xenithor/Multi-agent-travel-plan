import argparse
import sys

from src.nodes import graph
from src.schemas import TravelRequest

DEMO_REQUESTS = [
    TravelRequest(destination="杭州", days=3, budget=3000, preferences="自然风光+美食"),
    TravelRequest(destination="杭州", days=3, budget=1500, preferences="自然风光+美食"),
]


def plan(request: TravelRequest) -> None:
    print(
        f"\n{'=' * 60}\n"
        f"目的地：{request.destination}｜{request.days} 天｜"
        f"预算 {request.budget} 元｜偏好：{request.preferences}\n"
        f"{'=' * 60}"
    )
    try:
        result = graph.invoke({"request": request})
    except Exception as exc:
        print(f"调用失败（{type(exc).__name__}: {exc}）", file=sys.stderr)
        return

    it, bc, fp = result["itinerary"], result["budget_check"], result["final_plan"]

    print(f"\n【节点1 行程规划】共 {len(it.days)} 天")
    for i, day in enumerate(it.days, 1):
        print(f"  Day {i}: {day}")
    print("  花费明细：")
    for c in it.cost_items:
        print(f"    - {c.item}：{c.amount} 元")

    print(f"\n【节点2 预算审核】总额 {bc.total_cost} 元｜{'超支' if bc.over_budget else '未超支'}")
    print(f"  偏高项：{bc.overage_items}")
    print(f"  建议：{bc.suggestions}")

    print(f"\n【节点3 汇总润色】{fp.title}")
    print(fp.plan)
    print(f"\n（方案总额 {fp.total_cost} 元）")


def run_interactive() -> None:
    print("依次输入目的地、天数、预算、偏好；/exit 退出。")
    while True:
        try:
            destination = input("\n目的地：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            return
        if destination in {"/exit", "/quit"}:
            return
        if not destination:
            continue
        try:
            days = int(input("天数：").strip())
            budget = float(input("预算（元）：").strip())
        except ValueError:
            print("天数需为整数，预算需为数字。")
            continue
        preferences = input("偏好：").strip()
        plan(TravelRequest(destination=destination, days=days, budget=budget, preferences=preferences))


def main() -> None:
    parser = argparse.ArgumentParser(description="多智能体短途旅行规划")
    parser.add_argument("--demo", action="store_true", help="运行内置示例（含超支场景）")
    args = parser.parse_args()

    if args.demo:
        for request in DEMO_REQUESTS:
            plan(request)
    else:
        run_interactive()


if __name__ == "__main__":
    main()
