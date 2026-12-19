"""Re-select the lowest-EPI feasible dish for each country and budget quintile."""
import pandas as pd

from Dish_substitution import IMPACTS, RESULTS, SOURCE, load_dishes, select


def main():
    dishes = load_dishes()
    budgets = pd.read_csv(SOURCE / "Food_budgets.csv")
    daily = budgets.pivot(index="country", columns="quintile", values="budget_intd_day")
    base = select(dishes)
    frames = []
    for q in ["Q1", "Q2", "Q3", "Q4", "Q5"]:
        day = dishes.country.map(daily[q])
        if day.isna().any():
            raise ValueError(f"Missing daily budget for {q}")
        limit = 0.33 * day
        result = select(dishes, limit.to_numpy())
        out = result[["recipe_id", "recipe_name", "country", "category", "role"]].copy()
        out["quintile"] = q
        out["budget_intd_day"] = day
        out["meal_budget"] = limit
        out["cost_i"] = base.cost_i
        out["original_affordable"] = base.cost_i <= limit
        out["has_alt"] = base.has_alt
        out["unconstrained_id"] = base.best_swap_id
        out["unconstrained_cost"] = base.cost_j
        out["has_affordable_alt"] = result.has_alt
        out["constrained_id"] = result.best_swap_id
        out["constrained_cost"] = result.cost_j
        out["lambda"] = result["lambda"]
        out["candidate_n"] = result.candidate_n
        for k in IMPACTS:
            potential = base[k + "_i"] - base[k + "_j"]
            achieved = base[k + "_i"] - result[k + "_j"]
            out[k + "_potential"] = potential
            out[k + "_achieved"] = achieved
            out[k + "_foregone"] = potential - achieved
            out[k + "_retained_pct"] = 100 * achieved / potential.where(potential > 0)
        frames.append(out)
    RESULTS.mkdir(exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(RESULTS / "Affordability.csv", index=False)


if __name__ == "__main__":
    main()
