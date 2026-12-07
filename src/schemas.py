from typing import TypedDict

from pydantic import BaseModel, Field


class TravelRequest(BaseModel):
    destination: str
    days: int
    budget: float
    preferences: str


class CostItem(BaseModel):
    item: str = Field(description="花费类别：住宿、餐饮、当地交通、门票、往返大交通")
    amount: float = Field(description="该类别的估算金额（元）")


class Itinerary(BaseModel):
    days: list[str] = Field(description="每天的行程安排，每项对应一天；不要包含备注、总结或说明")
    cost_items: list[CostItem]


class BudgetAdvice(BaseModel):
    overage_items: list[str]
    suggestions: str


class BudgetCheck(BaseModel):
    total_cost: float
    over_budget: bool
    overage_items: list[str]
    suggestions: str


class FinalText(BaseModel):
    title: str
    plan: str


class FinalPlan(BaseModel):
    title: str
    plan: str
    total_cost: float


class TravelState(TypedDict):
    request: TravelRequest
    itinerary: Itinerary
    budget_check: BudgetCheck
    final_plan: FinalPlan
    attempts: int
