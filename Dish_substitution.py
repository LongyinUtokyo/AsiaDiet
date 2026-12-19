"""Select the lowest-EPI equal-energy alternative for each eligible recipe."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "SourceData"
RESULTS = ROOT / "Results"
IMPACTS = ["cc", "land", "water", "eutro", "acid"]

# Adult denominators (male, female), in the units given by the column names.
# The first 15 entries define MND. NRF uses two-decimal denominators.
MND = {
    "energy_kcal": (2638.95, 2216.85), "carb_g": (130, 130),
    "fiber_g": (38, 25), "protein_g": (56, 46), "vitamin_c_mg": (90, 75),
    "vitamin_a_rae_ug": (900, 700), "thiamine_mg": (1.2, 1.1),
    "riboflavin_mg": (1.3, 1.1), "niacin_mg": (16, 14),
    "calcium_mg": (1000, 1000), "copper_mg": (0.9, 0.9), "iron_mg": (8, 18),
    "phosphorus_mg": (700, 700), "zinc_mg": (11, 8), "potassium_mg": (3400, 2600),
}
POSITIVE = ["protein_g", "fiber_g", "iron_mg", "calcium_mg", "potassium_mg",
            "vitamin_a_rae_ug", "vitamin_c_mg", "zinc_mg", "riboflavin_mg"]
LIMIT = {"sodium_mg": (1500, 1500), "fat_g": (60.63, 50.94), "sugar_g": (32.99, 27.71)}


def score(frame, scale=1, *, deficit=False):
    scores = []
    for sex in (0, 1):
        def ratio(key, refs):
            return frame[key].to_numpy() * scale / refs[key][sex]

        if deficit:
            value = sum(np.maximum(1 - ratio(k, MND), 0) for k in MND) / len(MND)
        else:
            value = sum(np.minimum(ratio(k, MND), 1) for k in POSITIVE)
            value -= sum(np.minimum(ratio(k, LIMIT), 1) for k in LIMIT)
        scores.append(value)
    return np.mean(scores, axis=0)


def load_dishes():
    recipes = pd.read_csv(SOURCE / "Recipes.csv", dtype={"recipe_id": str})
    r = recipes.dropna(subset=["cost_serv"]).sort_values("recipe_id").copy()
    nutrients = list(MND) + list(LIMIT)
    r[nutrients] = r[nutrients].fillna(0)
    if not r.recipe_id.is_unique or not r.energy_kcal.gt(0).all():
        raise ValueError("Expected unique recipe IDs and positive energy.")
    impacts = r[[k + "_serv" for k in IMPACTS]]
    density = impacts.div(r.energy_kcal, axis=0) * 1000
    r["epi"] = density.rank(pct=True, method="average").mean(axis=1)
    r["nrf"] = score(r)
    r["mnd"] = score(r, deficit=True)
    eligible = r.role_excluded.astype(str).str.lower().isin(["false", "0"])
    return r.loc[eligible].reset_index(drop=True)


def select(d, budget=None):
    """Group matrices have original dishes in rows and candidate dishes in columns."""
    best = np.arange(len(d))
    count = np.zeros(len(d), dtype=int)
    minimum = np.full(len(d), np.nan)
    for _, group in d.groupby(["country", "category", "role"], dropna=False):
        ix = group.index.to_numpy()
        energy = group.energy_kcal.to_numpy()
        scale = energy[:, None] / energy
        ok = score(group, scale) >= group.nrf.to_numpy()[:, None]
        protein = group.protein_g.to_numpy()
        ok &= scale * protein >= 0.8 * protein[:, None]
        for k in IMPACTS:
            x = group[k + "_serv"].to_numpy()
            ok &= scale * x < x[:, None]
        np.fill_diagonal(ok, False)
        cost = scale * group.cost_serv.to_numpy()
        if budget is not None:
            ok &= cost <= budget[ix, None]
        count[ix] = ok.sum(axis=1)
        has = count[ix] > 0
        minimum[ix[has]] = np.where(ok, cost, np.inf).min(axis=1)[has]
        # Recipe IDs are sorted, so the first minimum resolves EPI ties.
        winner = np.where(ok, group.epi.to_numpy(), np.inf).argmin(axis=1)
        best[ix[has]] = ix[winner[has]]

    j = d.iloc[best].reset_index(drop=True)
    factor = (d.energy_kcal / j.energy_kcal).to_numpy()
    out = d[["recipe_id", "recipe_name", "country", "category", "role"]].copy()
    out["has_alt"] = count > 0
    out["best_swap_id"] = j.recipe_id
    out["best_swap_name"] = j.recipe_name
    out["lambda"] = factor
    out["candidate_n"] = count
    out["minimum_candidate_cost"] = minimum
    for k in ["energy_kcal", "protein_g", "cost", *IMPACTS]:
        col = k + "_serv" if k in ["cost", *IMPACTS] else k
        out[k + "_i"] = d[col]
        out[k + "_j"] = j[col] * factor
    out["nrf_i"], out["nrf_j"] = d.nrf, score(j, factor)
    out["mnd_i"], out["mnd_j"] = d.mnd, score(j, factor, deficit=True)
    out["EPI_i"], out["EPI_j"] = d.epi, j.epi
    return out


def main():
    out = select(load_dishes())
    for k in ["protein_g", "cost", "nrf", "mnd", "EPI"]:
        out[k + "_change"] = out[k + "_j"] - out[k + "_i"]
    for k in IMPACTS:
        original = out[k + "_i"]
        saved = original - out[k + "_j"]
        out[k + "_reduction"] = saved
        out[k + "_reduction_pct"] = 100 * saved / original.replace(0, np.nan)
    RESULTS.mkdir(exist_ok=True)
    out.to_csv(RESULTS / "Dish_substitution.csv", index=False)


if __name__ == "__main__":
    main()
