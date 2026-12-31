"""Second step: read the Earth Engine table, compute the results, draw the figures.

Needs: pip install pandas matplotlib statsmodels rasterio
Run:   python scripts/BBCe_drought_analysis_plot.py inputs/bbce_brandenburg_2018.csv inputs/z2018_map.tif
       (the map file is optional)
"""
import sys
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

MIN_PIXELS = 40  # a 10 km cell holds about 1,600 MODIS pixels
COVERS = {"forest": ("Forest", "#257de0"), "grass": ("Grassland", "#f47230")}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

data = pd.read_csv(sys.argv[1]).rename(columns=lambda c: c.replace("_mean", ""))
print(f"{len(data)} cells, April to August rain in 2018: {data['rain_share'].mean():.0%} of normal "
      f"(from {data['rain_share'].min():.0%} to {data['rain_share'].max():.0%})")


def cells(cover, min_pixels=MIN_PIXELS):
    """Cells with enough pixels of this land cover, with short column names."""
    keep = data[data[f"{cover}_z2018_count"] >= min_pixels]
    return keep.rename(columns={f"{cover}_z2018": "z", f"{cover}_z2019": "z_next",
                                f"{cover}_hit": "hit", f"{cover}_z2018_count": "pixels"})


def diversity_effect(table, formula):
    model = smf.ols(formula, data=table).fit(cov_type="HC1")
    low, high = model.conf_int().loc["shannon"]
    return f"{model.params['shannon']:+.2f} (95% interval {low:+.2f} to {high:+.2f})"


# ---------- Results and checks ----------
for cover, (name, _) in COVERS.items():
    sub = cells(cover)
    print(f"\n{name}: {len(sub)} cells")
    print(f"  mean z 2018: {sub['z'].mean():.2f}, 2019: {sub['z_next'].mean():.2f}")
    print(f"  share of pixels hit in 2018: {sub['hit'].mean():.0%}")
    print(f"  cells with a lower z in 2019 than in 2018: {(sub['z_next'] < sub['z']).mean():.0%}")
    print(f"  MAIN effect of diversity: {diversity_effect(sub, 'z ~ shannon + rain_share')}")
    print(f"  check, without rain:      {diversity_effect(sub, 'z ~ shannon')}")
    for m in (1, 100, 200):
        t = cells(cover, m)
        print(f"  check, {m}+ pixels ({len(t)} cells): {diversity_effect(t, 'z ~ shannon + rain_share')}")
    for m in (40, 200):
        t = cells(cover, m)
        print(f"  check, {m}+ pixels, plus {name.lower()} area: "
              f"{diversity_effect(t, 'z ~ shannon + rain_share + pixels')}")

both = data[(data["forest_z2018_count"] >= MIN_PIXELS) & (data["grass_z2018_count"] >= MIN_PIXELS)]
print(f"\nCells with both: {len(both)}, grassland worse than forest in 2018: "
      f"{(both['grass_z2018'] < both['forest_z2018']).mean():.0%}")

# ---------- Figure: two years, then diversity ----------
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.1, 1.3, 1.3]})
ax = axes[0]
for (cover, (name, colour)), shift in zip(COVERS.items(), (-0.06, 0.06)):
    sub = cells(cover)
    for x, column in enumerate(["z", "z_next"]):
        q1, q3 = sub[column].quantile([0.25, 0.75])
        ax.plot([x + shift] * 2, [q1, q3], color=colour, linewidth=2, alpha=0.45)
    means = [sub["z"].mean(), sub["z_next"].mean()]
    ax.plot([shift, 1 + shift], means, color=colour, linewidth=2, marker="o", markersize=7)
    ax.annotate(name, (shift, means[0]), xytext=(-8, 0), textcoords="offset points", ha="right", va="center")
ax.set_xlim(-0.95, 1.3)
ax.set_xticks([0, 1], ["2018", "2019"])
ax.set_title("a) Two summers", loc="left", fontsize=9)
ax.set_ylabel("Greenness (z-score, 0 = normal)")
for ax, (cover, (name, colour)), letter in zip(axes[1:], COVERS.items(), "bc"):
    sub = cells(cover)
    ax.scatter(sub["shannon"], sub["z"], s=16, color=colour, edgecolor="white", linewidth=0.4)
    ax.set_title(f"{letter}) {name}, 2018", loc="left", fontsize=9)
    ax.set_xlabel("Landscape diversity")
    ax.set_xlim(0.2, 2.15)
for ax in axes:
    ax.axhline(0, color="#666666", linewidth=0.8)
    ax.set_ylim(-4, 1.1)
fig.tight_layout()
fig.savefig("figure_results.png", dpi=300)

# ---------- Map ----------
if len(sys.argv) > 2:
    import rasterio
    with rasterio.open(sys.argv[2]) as src:
        z = src.read(1, masked=True)
        left, bottom, right, top = src.bounds
    z = pd.DataFrame(z.filled(float("nan"))).to_numpy()
    valid = z[z == z]  # leaves out empty pixels
    print(f"Map: {(valid < 0).mean():.0%} of pixels were less green than normal in 2018")
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    # The scale stops at -3 and +3. A few extreme pixels would hide the pattern otherwise.
    image = ax.imshow(z, cmap="BrBG", vmin=-3, vmax=3, extent=(left, right, bottom, top))
    bar = fig.colorbar(image, ax=ax, shrink=0.45, aspect=22, pad=0.02, extend="both")
    bar.set_label("Greenness (z-score),\nJuly and August 2018", fontsize=7)
    bar.ax.tick_params(labelsize=7)
    ax.plot([left, left + 50000], [bottom + 5000] * 2, color="black", linewidth=2)
    ax.text(left + 25000, bottom + 9000, "50 km", ha="center")
    ax.axis("off")
    fig.savefig("figure_map.png", dpi=300, bbox_inches="tight")
print("\nFigures saved.")
