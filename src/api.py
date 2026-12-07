from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.nodes import graph
from src.schemas import BudgetCheck, FinalPlan, TravelRequest

app = FastAPI(title="多智能体短途旅行规划")


class PlanResponse(BaseModel):
    final_plan: FinalPlan
    budget_check: BudgetCheck


@app.post("/plan", response_model=PlanResponse)
def plan(request: TravelRequest) -> PlanResponse:
    try:
        result = graph.invoke({"request": request})
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}")
    return PlanResponse(
        final_plan=result["final_plan"],
        budget_check=result["budget_check"],
    )
