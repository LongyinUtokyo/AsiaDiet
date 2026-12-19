# AsiaDiet

Analysis code for dish substitution and food-budget affordability.

- `Dish_substitution.py`: selects qualifying lower-impact, equal-energy substitutions.
- `Affordability.py`: repeats the selection under country-by-quintile food budgets.

The scripts were tested with NumPy 2.3.5 and pandas 2.2.3 using the study inputs. Run `python Dish_substitution.py` and then `python Affordability.py`. These scripts require the study-specific `SourceData/Recipes.csv` and `SourceData/Food_budgets.csv`, which are not included here; this repository is not a standalone reproduction package. Outputs are written to `Results/`.

Related published source: Huang et al., [Dish-level carbon and nutrition dataset for 4,403 Asian recipes](https://doi.org/10.1038/s41597-025-06180-5), with [versioned baseline data](https://doi.org/10.6084/m9.figshare.25999843.v3). The baseline data are not a drop-in replacement for the study inputs.
