"""Run the exploratory analysis and save figures from the synthetic NGO datasets."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

from .common import DATE_COLUMNS, load_datasets, parse_dates


def run_eda(data_dir: Path, output_dir: Path) -> None:
    """Generate the notebook's EDA tables and chart files from cleaned CSVs."""
    global _figure_number
    _figure_number = 0
    output_dir.mkdir(parents=True, exist_ok=True)
    datasets = load_datasets(data_dir)
    parse_dates(datasets)
    cleaned_datasets = datasets
    assistance, donations, donors, households, programs = (datasets[s] for s in ("assistance", "donations", "donors", "households", "programs"))
    def display(value):
        if hasattr(value, "to_string"):
            print(value.to_string())
        else:
            print(value)
    def _save_figure():
        global _figure_number
        _figure_number += 1
        path = output_dir / f"eda_{_figure_number:02d}.png"
        plt.savefig(path, dpi=150, bbox_inches="tight")
        print(f"Saved {path}")
        plt.close()
    # Analysis section from notebook cell 2.
    from pathlib import Path

    import matplotlib.pyplot as plt
    import matplotlib.ticker as mtick
    import numpy as np
    import pandas as pd
    import seaborn as sns

    pd.set_option("display.max_columns", 50)
    pd.set_option("display.width", 200)

    sns.set_theme(style="darkgrid", context="notebook")
    plt.rcParams.update({
        "figure.figsize": (10, 5),   # sensible default; override per plot
        "axes.titleweight": "bold",
        "axes.titlesize": 13,
    })

    MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    M_FMT = mtick.FuncFormatter(lambda x, _: f"{x / 1e6:,.0f}M")   # axis formatter: 1_500_000 -> "2M"


    def style(ax, title, xlabel=None, ylabel=None):
        """Apply title/labels in one call."""
        ax.set_title(title)
        if xlabel is not None:
            ax.set_xlabel(xlabel)
        if ylabel is not None:
            ax.set_ylabel(ylabel)
        return ax

    # Analysis section from notebook cell 5.
    def lookup(df, key, col):
        """key -> value Series; drops duplicate keys so .map() can never fail on a non-unique index."""
        return df.drop_duplicates(key).set_index(key)[col]


    # Ordinal poverty ranking derived from data: category with the lowest median income = poorest (rank 0)
    poverty_order = (
        households.groupby("poverty_category")["monthly_income"].median().sort_values().index.tolist()
    )
    poverty_rank = {c: i for i, c in enumerate(poverty_order)}
    print("Poverty order (poorest to least poor):", poverty_order)

    # Households
    households["income_per_capita"] = households["monthly_income"] / households["family_size"].replace(0, np.nan)
    households["received_aid"] = households["household_id"].isin(assistance["household_id"])

    # Assistance
    assistance["poverty_category"] = assistance["household_id"].map(lookup(households, "household_id", "poverty_category"))
    assistance["district"] = assistance["household_id"].map(lookup(households, "household_id", "district"))
    assistance["verify_lag_days"] = (assistance["verified_date"] - assistance["given_date"]).dt.days

    # Donations
    donations["year"] = donations["donation_date"].dt.year
    donations["month"] = donations["donation_date"].dt.month
    donations["donor_type"] = donations["donor_id"].map(lookup(donors, "donor_id", "donor_type"))
    donations["donor_country"] = donations["donor_id"].map(lookup(donors, "donor_id", "country"))

    # Analysis section from notebook cell 7.
    PK = {
        "assistance": "assistance_id", "donations": "donation_id", "donors": "donor_id",
        "households": "household_id", "programs": "program_id",
    }

    overview = pd.DataFrame([
        {
            "dataset": name,
            "rows": len(df),
            "columns": df.shape[1],
            "missing_cells_%": round(df.isna().to_numpy().mean() * 100, 2),
            "duplicate_rows": int(df.duplicated().sum()),
            "duplicate_primary_keys": int(df[PK[name]].duplicated().sum()),
            "memory_MB": round(df.memory_usage(deep=True).sum() / 1e6, 1),
        }
        for name, df in cleaned_datasets.items()
    ]).set_index("dataset")
    overview

    # Analysis section from notebook cell 9.
    for name, df in cleaned_datasets.items():
        miss = df.isna().sum()
        miss = miss[miss > 0]
        if miss.empty:
            print(f"{name}: no missing values\n")
            continue
        print(f"{name}")
        display(
            pd.DataFrame({"missing": miss, "missing_%": (miss / len(df) * 100).round(2)})
            .sort_values("missing", ascending=False)
        )

    # Analysis section from notebook cell 11.
    checks = {
        "assistance.household_id not in households": ~assistance["household_id"].isin(households["household_id"]),
        "assistance.program_id not in programs":      ~assistance["program_id"].isin(programs["program_id"]),
        "donations.donor_id not in donors":           ~donations["donor_id"].isin(donors["donor_id"]),
        "donations.program_id not in programs":       donations["program_id"].notna() & ~donations["program_id"].isin(programs["program_id"]),
        "verified_date earlier than given_date":      assistance["verified_date"] < assistance["given_date"],
        "program end_date earlier than start_date":   programs["end_date"] < programs["start_date"],
        "children_count greater than family_size":    households["children_count"] > households["family_size"],
        "household monthly_income <= 0":              households["monthly_income"] <= 0,
        "assistance value <= 0":                      assistance["value"] <= 0,
        "donation amount_pkr <= 0":                   donations["amount_pkr"] <= 0,
    }
    pd.Series({k: int(v.sum()) for k, v in checks.items()}, name="violations").to_frame()

    # Analysis section from notebook cell 13.
    date_fields = {
        "assistance.given_date": assistance["given_date"],
        "donations.donation_date": donations["donation_date"],
        "donors.joined_date": donors["joined_date"],
        "households.registered_date": households["registered_date"],
        "programs.start_date": programs["start_date"],
        "programs.end_date": programs["end_date"],
    }
    pd.DataFrame({k: {"min": v.min(), "max": v.max(), "missing": int(v.isna().sum())} for k, v in date_fields.items()}).T

    # Analysis section from notebook cell 15.
    for name, df in cleaned_datasets.items():
        num = df.select_dtypes("number").drop(columns=["phone", "year", "month"], errors="ignore")
        if num.empty:
            continue
        print(f"{name.upper()}")
        display(num.describe(percentiles=[0.01, 0.5, 0.99]).T.round(2))

    # Analysis section from notebook cell 17.
    CAT_COLS = {
        "assistance": ["aid_type", "delivered_by", "is_verified"],
        "donations":  ["currency", "method", "is_recurring"],
        "donors":     ["donor_type", "country", "is_anonymous", "is_active"],
        "households": ["gender", "housing_type", "poverty_category", "has_disability"],
        "programs":   ["sector", "target_district", "is_active"],
    }
    for name, cols in CAT_COLS.items():
        for col in cols:
            vc = cleaned_datasets[name][col].value_counts(dropna=False)
            out = pd.DataFrame({"count": vc, "share_%": (vc / vc.sum() * 100).round(1)}).head(10)
            print(f"{name}.{col}  ({cleaned_datasets[name][col].nunique()} unique)")
            display(out)

    # Analysis section from notebook cell 19.
    aid_counts = assistance["aid_type"].value_counts()
    don_by_month = donations["month"].value_counts().sort_index()
    don_by_month.index = [MONTHS[int(m) - 1] for m in don_by_month.index]
    country_counts = donors["country"].value_counts().head(10)
    poverty_counts = households["poverty_category"].value_counts().reindex(poverty_order)

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    sns.barplot(x=aid_counts.index, y=aid_counts.values, ax=axes[0, 0])
    style(axes[0, 0], "Assistance Events by Aid Type", "Aid type", "Count")

    sns.barplot(x=don_by_month.index, y=don_by_month.values, ax=axes[0, 1])
    style(axes[0, 1], "Donations by Calendar Month (all years pooled)", "Month", "Number of donations")

    sns.barplot(x=country_counts.index, y=country_counts.values, ax=axes[1, 0])
    style(axes[1, 0], "Donors per Country (top 10)", "Country", "Donors")
    axes[1, 0].tick_params(axis="x", rotation=45)

    sns.barplot(x=poverty_counts.index, y=poverty_counts.values, ax=axes[1, 1])
    style(axes[1, 1], "Households by Poverty Category (poorest → least poor)", "Poverty category", "Households")
    axes[1, 1].tick_params(axis="x", rotation=30)

    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 21.
    by_method = donations.groupby("method")["amount_pkr"].sum().sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(x=by_method.index, y=by_method.values, ax=ax)
    ax.bar_label(ax.containers[0], labels=[f"{v / by_method.sum():.1%}" for v in by_method.values], padding=3)
    ax.yaxis.set_major_formatter(M_FMT)
    style(ax, "Total Donations Received by Payment Method", "Payment method", "Amount (PKR)")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 23.
    avg_income = households.groupby("district")["monthly_income"].mean().sort_values(ascending=False)
    plot_income = avg_income if len(avg_income) <= 30 else pd.concat([avg_income.head(15), avg_income.tail(15)])

    fig, ax = plt.subplots(figsize=(10, max(5, 0.3 * len(plot_income))))
    sns.barplot(x=plot_income.values, y=plot_income.index, ax=ax)
    ax.axvline(households["monthly_income"].mean(), color="red", ls="--", label="Overall mean")
    ax.legend()
    style(ax, "Average Monthly Household Income by District" + (" (top & bottom 15)" if len(avg_income) > 30 else ""),
          "Monthly income (PKR)", "District")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 25.
    reg = (
        households.dropna(subset=["registered_date"])
        .set_index("registered_date")
        .resample("MS")["household_id"].count()
    )

    fig, ax = plt.subplots(figsize=(14, 5))
    sns.lineplot(x=reg.index, y=reg.values, marker="o", markersize=4, linewidth=1, label="Monthly", ax=ax)
    sns.lineplot(x=reg.index, y=reg.rolling(3).mean().values, linewidth=2.5, color="red", label="3-month rolling mean", ax=ax)
    style(ax, "New Household Registrations per Month", "Month", "Households registered")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 27.
    corr_df = households[["family_size", "children_count", "monthly_income", "income_per_capita", "has_disability"]].copy()
    corr_df["poverty_level (0=poorest)"] = households["poverty_category"].map(poverty_rank)
    corr = corr_df.corr(method="spearman")

    fig, ax = plt.subplots(figsize=(9, 7))
    sns.heatmap(corr, mask=np.triu(np.ones_like(corr, dtype=bool), k=1), annot=True, fmt=".2f",
                cmap="coolwarm", vmin=-1, vmax=1, center=0, linewidths=0.5, square=True, ax=ax)
    style(ax, "Spearman Correlation — Household Characteristics")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 29.
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.histplot(households, x="family_size", discrete=True, ax=axes[0])
    style(axes[0], "Family Size Distribution", "Family size", "Households")
    sns.histplot(households, x="children_count", discrete=True, ax=axes[1])
    style(axes[1], "Children per Household", "Number of children", "Households")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 31.
    monthly_aid = (
        assistance.dropna(subset=["given_date"])
        .set_index("given_date")
        .resample("MS")
        .agg(events=("assistance_id", "count"), value=("value", "sum"))
    )

    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    sns.lineplot(x=monthly_aid.index, y=monthly_aid["events"], ax=axes[0])
    style(axes[0], "Assistance Events per Month", None, "Events")
    sns.lineplot(x=monthly_aid.index, y=monthly_aid["value"], color="darkorange", ax=axes[1])
    axes[1].yaxis.set_major_formatter(M_FMT)
    style(axes[1], "Assistance Value Delivered per Month", "Month", "Value (PKR)")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 33.
    dis_share = households.loc[households["has_disability"] == 1, "gender"].value_counts()
    dis_rate = households.groupby("gender")["has_disability"].mean().mul(100)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].pie(dis_share.values, labels=dis_share.index, autopct="%1.1f%%", startangle=90)
    axes[0].set_title("Share of Disabled Households by Gender")
    sns.barplot(x=dis_rate.index, y=dis_rate.values, ax=axes[1])
    axes[1].bar_label(axes[1].containers[0], fmt="%.1f%%", padding=3)
    style(axes[1], "Disability Rate within Each Gender", "Gender", "% of households with disability")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 35.
    prog_lookup = programs.drop_duplicates("program_id").set_index("program_id")
    top_prog = assistance["program_id"].value_counts().head(15)
    labels = top_prog.index.to_series().map(prog_lookup["program_code"]).fillna(top_prog.index.to_series()).values

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(x=top_prog.values, y=labels, ax=ax)
    style(ax, "Top 15 Programs by Number of Assistance Events", "Assistance events", "Program code")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 37.
    households_by_aid = (
        assistance.groupby("aid_type")["household_id"].nunique()
        .sort_values(ascending=False)
        .rename("households")
        .to_frame()
    )
    households_by_aid["% of all households"] = (households_by_aid["households"] / len(households) * 100).round(1)
    display(households_by_aid)

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(x=households_by_aid.index, y=households_by_aid["households"], ax=ax)
    ax.bar_label(ax.containers[0], fmt="{:,.0f}", padding=3)
    style(ax, "Unique Households Assisted by Aid Type", "Aid type", "Households")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 39.
    inc = households["monthly_income"].dropna()

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    sns.histplot(inc[inc <= inc.quantile(0.99)], bins=50, kde=True, ax=axes[0])
    style(axes[0], "Monthly Income (clipped at 99th pct)", "PKR", "Households")
    sns.histplot(inc[inc > 0], bins=50, log_scale=True, kde=True, ax=axes[1])
    style(axes[1], "Monthly Income (log scale)", "PKR (log)", "Households")
    sns.boxplot(x=inc, ax=axes[2])
    style(axes[2], "Monthly Income — Boxplot", "PKR")
    plt.tight_layout()
    _save_figure()

    print(f"Skewness: {inc.skew():.2f} | Mean: {inc.mean():,.0f} | Median: {inc.median():,.0f}")

    # Analysis section from notebook cell 41.
    pos_assist = assistance[assistance["value"] > 0]

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.boxplot(data=pos_assist, x="aid_type", y="value", order=aid_counts.index, showfliers=False, ax=axes[0])
    axes[0].set_yscale("log")
    style(axes[0], "Assistance Value per Event by Aid Type (log scale)", "Aid type", "Value (PKR, log)")

    aid_value = assistance.groupby("aid_type")["value"].sum().sort_values(ascending=False)
    sns.barplot(x=aid_value.index, y=aid_value.values, ax=axes[1])
    axes[1].yaxis.set_major_formatter(M_FMT)
    style(axes[1], "Total Value Delivered by Aid Type", "Aid type", "Value (PKR)")
    plt.tight_layout()
    _save_figure()

    assistance.groupby("aid_type")["value"].agg(events="count", total="sum", mean="mean", median="median").round(0).sort_values("total", ascending=False)

    # Analysis section from notebook cell 43.
    don_amt = donations.loc[donations["amount_pkr"] > 0, "amount_pkr"]

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.histplot(don_amt, bins=50, log_scale=True, ax=axes[0])
    style(axes[0], "Donation Amount Distribution (log scale)", "Amount (PKR, log)", "Donations")

    common = don_amt.value_counts().head(10).sort_index()
    sns.barplot(x=common.index.astype(int).astype(str), y=common.values, ax=axes[1])
    style(axes[1], "10 Most Frequent Donation Amounts", "Amount (PKR)", "Donations")
    axes[1].tick_params(axis="x", rotation=45)
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 45.
    def iqr_summary(s: pd.Series) -> pd.Series:
        s = s.dropna()
        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (s < lo) | (s > hi)
        return pd.Series({"n": len(s), "lower_fence": lo, "upper_fence": hi,
                          "outliers": int(mask.sum()), "outlier_%": round(mask.mean() * 100, 2)})


    pd.DataFrame({
        "households.monthly_income": iqr_summary(households["monthly_income"]),
        "households.family_size": iqr_summary(households["family_size"]),
        "assistance.value": iqr_summary(assistance["value"]),
        "donations.amount_pkr": iqr_summary(donations["amount_pkr"]),
    }).T.round(1)

    # Analysis section from notebook cell 47.
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.boxplot(data=households, x="poverty_category", y="monthly_income", order=poverty_order, showfliers=False, ax=axes[0])
    style(axes[0], "Monthly Income by Poverty Category", "Poverty category", "Monthly income (PKR)")
    sns.boxplot(data=households, x="poverty_category", y="family_size", order=poverty_order, showfliers=False, ax=axes[1])
    style(axes[1], "Family Size by Poverty Category", "Poverty category", "Family size")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 49.
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.lineplot(data=households, x="family_size", y="monthly_income", errorbar=("ci", 95), ax=axes[0])
    style(axes[0], "Mean Monthly Income by Family Size (95% CI)", "Family size", "Monthly income (PKR)")
    sns.lineplot(data=households, x="family_size", y="income_per_capita", errorbar=("ci", 95), color="darkorange", ax=axes[1])
    style(axes[1], "Mean Income per Capita by Family Size (95% CI)", "Family size", "Income per person (PKR)")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 51.
    housing_poverty = pd.crosstab(households["housing_type"], households["poverty_category"], normalize="index")[poverty_order]

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(housing_poverty, annot=True, fmt=".0%", cmap="YlOrRd", ax=ax)
    style(ax, "Poverty Mix within Each Housing Type", "Poverty category", "Housing type")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 53.
    aid_by_poverty = pd.crosstab(assistance["poverty_category"], assistance["aid_type"], normalize="index").reindex(poverty_order)

    fig, axes = plt.subplots(1, 2, figsize=(16, 5))
    sns.heatmap(aid_by_poverty, annot=True, fmt=".0%", cmap="Blues", ax=axes[0])
    style(axes[0], "Aid-Type Mix within Each Poverty Category", "Aid type", "Poverty category")

    avg_value_poverty = assistance.groupby("poverty_category")["value"].mean().reindex(poverty_order)
    sns.barplot(x=avg_value_poverty.index, y=avg_value_poverty.values, ax=axes[1])
    axes[1].bar_label(axes[1].containers[0], fmt="{:,.0f}", padding=3)
    style(axes[1], "Average Value per Assistance Event by Poverty Category", "Poverty category", "PKR")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 55.
    assistance["is_verified_num"] = assistance["is_verified"].astype(float)

    by_channel = assistance.groupby("delivered_by").agg(
        events=("assistance_id", "count"),
        verified_rate=("is_verified_num", "mean"),
        median_lag_days=("verify_lag_days", "median"),
    ).sort_values("events", ascending=False)
    display(by_channel.round(3))

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.barplot(x=by_channel["events"], y=by_channel.index, ax=axes[0])
    style(axes[0], "Assistance Events by Delivery Channel", "Events", "Delivered by")
    sns.barplot(x=by_channel["verified_rate"] * 100, y=by_channel.index, color="seagreen", ax=axes[1])
    style(axes[1], "Verification Rate by Delivery Channel", "% verified", "")
    axes[1].set_xlim(0, 100)
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 57.
    lag = assistance["verify_lag_days"].dropna()

    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(lag[lag <= lag.quantile(0.99)], bins=40, ax=ax)
    ax.axvline(lag.median(), color="red", ls="--", label=f"Median = {lag.median():.0f} days")
    ax.legend()
    style(ax, "Verification Lag (clipped at 99th pct)", "Days from delivery to verification", "Assistance events")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 59.
    yearly = donations.groupby("year").agg(total_pkr=("amount_pkr", "sum"), donations=("donation_id", "count"),
                                           avg_gift=("amount_pkr", "mean"))
    display(yearly.round(0))

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    sns.barplot(x=yearly.index.astype(int).astype(str), y=yearly["total_pkr"], ax=axes[0])
    axes[0].yaxis.set_major_formatter(M_FMT)
    style(axes[0], "Total Donations per Year", "Year", "Amount (PKR)")
    sns.barplot(x=yearly.index.astype(int).astype(str), y=yearly["avg_gift"], color="darkorange", ax=axes[1])
    style(axes[1], "Average Donation per Year", "Year", "Amount (PKR)")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 61.
    season = (
        donations.pivot_table(index="year", columns="month", values="amount_pkr", aggfunc="sum")
        .reindex(columns=range(1, 13)) / 1e6
    )
    season.columns = MONTHS

    fig, ax = plt.subplots(figsize=(13, 5))
    sns.heatmap(season, annot=True, fmt=".0f", cmap="YlGnBu", linewidths=0.5, cbar_kws={"label": "PKR millions"}, ax=ax)
    style(ax, "Donation Value by Year and Month (PKR millions)", "Month", "Year")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 63.
    rec = (
        donations.assign(type=donations["is_recurring"].map({0: "One-time", 1: "Recurring"}))
        .groupby("type")["amount_pkr"].agg(donations="count", total_pkr="sum", avg_pkr="mean")
    )
    display(rec.round(0))

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    axes[0].pie(rec["donations"], labels=rec.index, autopct="%1.1f%%", startangle=90)
    axes[0].set_title("Share of Donations (count)")
    axes[1].pie(rec["total_pkr"], labels=rec.index, autopct="%1.1f%%", startangle=90)
    axes[1].set_title("Share of Donation Value (PKR)")
    cur = donations["currency"].value_counts()
    sns.barplot(x=cur.index, y=cur.values, ax=axes[2])
    style(axes[2], "Donations by Original Currency", "Currency", "Donations")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 65.
    by_type = donations.groupby("donor_type")["amount_pkr"].agg(donations="count", total_pkr="sum", avg_pkr="mean").sort_values("total_pkr", ascending=False)
    display(by_type.round(0))

    by_country = donations.groupby("donor_country")["amount_pkr"].sum().sort_values(ascending=False).head(10)

    fig, axes = plt.subplots(1, 2, figsize=(16, 5))
    sns.barplot(x=by_type.index, y=by_type["total_pkr"], ax=axes[0])
    axes[0].yaxis.set_major_formatter(M_FMT)
    style(axes[0], "Donation Value by Donor Type", "Donor type", "Amount (PKR)")
    sns.barplot(x=by_country.values, y=by_country.index, ax=axes[1])
    axes[1].xaxis.set_major_formatter(M_FMT)
    style(axes[1], "Donation Value by Donor Country (top 10)", "Amount (PKR)", "Country")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 67.
    donor_totals = donations.groupby("donor_id")["amount_pkr"].sum().sort_values(ascending=False)
    donor_names = donor_totals.head(10).index.to_series().map(lookup(donors, "donor_id", "name")).fillna("Unknown").values

    cum_share = donor_totals.cumsum() / donor_totals.sum()
    pct_donors = np.arange(1, len(donor_totals) + 1) / len(donor_totals)

    fig, axes = plt.subplots(1, 2, figsize=(17, 6))
    sns.barplot(x=donor_totals.head(10).values, y=donor_names, ax=axes[0])
    axes[0].xaxis.set_major_formatter(M_FMT)
    style(axes[0], "Top 10 Donors by Total Given", "Total donated (PKR)", "Donor")

    axes[1].plot(pct_donors * 100, cum_share.values * 100, linewidth=2)
    axes[1].plot([0, 100], [0, 100], ls="--", color="grey", label="Perfect equality")
    axes[1].legend()
    style(axes[1], "Donor Concentration Curve", "% of donors (largest first)", "Cumulative % of money")
    plt.tight_layout()
    _save_figure()

    top10pct = cum_share.iloc[max(int(len(donor_totals) * 0.10) - 1, 0)]
    top1pct = cum_share.iloc[max(int(len(donor_totals) * 0.01) - 1, 0)]
    repeat_rate = (donations["donor_id"].value_counts() > 1).mean()
    print(f"Top 1% of donors give {top1pct:.1%} of the money | top 10% give {top10pct:.1%}")
    print(f"Donors with more than one donation: {repeat_rate:.1%}")

    # Analysis section from notebook cell 69.
    joined = donors.dropna(subset=["joined_date"]).assign(year=lambda d: d["joined_date"].dt.year)
    joined_by_year = joined.groupby(["year", "donor_type"]).size().unstack(fill_value=0)

    fig, ax = plt.subplots(figsize=(11, 5))
    joined_by_year.plot(kind="bar", stacked=True, ax=ax)
    style(ax, "New Donors per Year by Donor Type", "Year joined", "New donors")
    ax.legend(title="Donor type")
    ax.tick_params(axis="x", rotation=0)
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 71.
    sector = programs.groupby("sector").agg(programs=("program_id", "count"), budget=("budget", "sum"),
                                            target_households=("target_households", "sum")).sort_values("budget", ascending=False)
    display(sector)

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    sns.barplot(x=sector.index, y=sector["programs"], ax=axes[0])
    style(axes[0], "Programs per Sector", "Sector", "Programs")
    sns.barplot(x=sector.index, y=sector["budget"], ax=axes[1])
    axes[1].yaxis.set_major_formatter(M_FMT)
    style(axes[1], "Total Budget per Sector", "Sector", "Budget (PKR)")
    sns.barplot(x=sector.index, y=sector["target_households"], ax=axes[2])
    style(axes[2], "Target Households per Sector", "Sector", "Households")
    for a in axes:
        a.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 73.
    reached = assistance.groupby("program_id")["household_id"].nunique().rename("reached_households")
    prog = (
        programs.drop_duplicates("program_id").set_index("program_id")[["program_code", "sector", "budget", "target_households", "is_active"]]
        .join(reached)
        .fillna({"reached_households": 0})
    )
    prog["reach_%"] = prog["reached_households"] / prog["target_households"].replace(0, np.nan) * 100
    prog_sorted = prog.sort_values("reach_%", ascending=False)

    fig, ax = plt.subplots(figsize=(10, max(6, 0.28 * len(prog_sorted))))
    sns.barplot(x=prog_sorted["reach_%"], y=prog_sorted["program_code"], hue=prog_sorted["sector"], dodge=False, ax=ax)
    ax.axvline(100, color="red", ls="--", label="Target = 100%")
    ax.legend(title="Sector", bbox_to_anchor=(1.02, 1), loc="upper left")
    style(ax, "Program Reach vs Target", "Reach (% of target households)", "Program")
    plt.tight_layout()
    _save_figure()

    print(f"Programs below 100% of target: {(prog['reach_%'] < 100).sum()} of {prog['reach_%'].notna().sum()}")

    # Analysis section from notebook cell 75.
    fund = donations.groupby("program_id")["amount_pkr"].sum().rename("donated_pkr")
    spent = assistance.groupby("program_id")["value"].sum().rename("aid_value_pkr")
    flow = prog.join(fund).join(spent).fillna({"donated_pkr": 0, "aid_value_pkr": 0})
    flow = flow[(flow["donated_pkr"] > 0) & (flow["aid_value_pkr"] > 0)]

    fig, ax = plt.subplots(figsize=(9, 7))
    sns.scatterplot(data=flow, x="donated_pkr", y="aid_value_pkr", hue="sector", s=80, ax=ax)
    lims = [min(flow["donated_pkr"].min(), flow["aid_value_pkr"].min()), max(flow["donated_pkr"].max(), flow["aid_value_pkr"].max())]
    ax.plot(lims, lims, ls="--", color="grey", label="Aid value = donations")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
    style(ax, "Donations Received vs Aid Value Delivered (per program, log-log)", "Donations (PKR, log)", "Aid value delivered (PKR, log)")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 77.
    top_districts = households["district"].value_counts().head(10).index
    mix = (
        pd.crosstab(households.loc[households["district"].isin(top_districts), "district"],
                    households.loc[households["district"].isin(top_districts), "poverty_category"], normalize="index")
        [poverty_order]
        .loc[top_districts]
    )

    fig, axes = plt.subplots(1, 2, figsize=(17, 6))
    dist_counts = households["district"].value_counts().head(15)
    sns.barplot(x=dist_counts.values, y=dist_counts.index, ax=axes[0])
    style(axes[0], "Households by District (top 15)", "Households", "District")
    mix.plot(kind="barh", stacked=True, ax=axes[1], colormap="RdYlGn_r")
    axes[1].xaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    axes[1].invert_yaxis()
    style(axes[1], "Poverty Mix in the 10 Largest Districts", "Share of households", "")
    axes[1].legend(title="Poverty category", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 79.
    cov_poverty = households.groupby("poverty_category")["received_aid"].mean().reindex(poverty_order) * 100

    cov_district = households.groupby("district")["received_aid"].agg(coverage="mean", households="count")
    cov_district = cov_district[cov_district["households"] >= 30].sort_values("coverage", ascending=False)
    cov_plot = cov_district if len(cov_district) <= 20 else pd.concat([cov_district.head(10), cov_district.tail(10)])

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    sns.barplot(x=cov_poverty.index, y=cov_poverty.values, ax=axes[0])
    axes[0].bar_label(axes[0].containers[0], fmt="%.1f%%", padding=3)
    style(axes[0], "Aid Coverage by Poverty Category", "Poverty category", "% of households with ≥1 aid event")
    axes[0].tick_params(axis="x", rotation=30)

    sns.barplot(x=cov_plot["coverage"] * 100, y=cov_plot.index, ax=axes[1])
    axes[1].axvline(households["received_aid"].mean() * 100, color="red", ls="--", label="Overall")
    axes[1].legend()
    style(axes[1], "Aid Coverage by District" + (" (top & bottom 10)" if len(cov_district) > 20 else ""), "% of households with ≥1 aid event", "District")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 81.
    cov_dis = (households.groupby("has_disability")["received_aid"].mean() * 100).rename(index={0: "No disability", 1: "Disability"})
    avg_events = (assistance.groupby("household_id").size()
                  .reindex(households["household_id"]).fillna(0).groupby(households["has_disability"].values).mean()
                  .rename(index={0: "No disability", 1: "Disability"}))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    sns.barplot(x=cov_dis.index, y=cov_dis.values, ax=axes[0])
    axes[0].bar_label(axes[0].containers[0], fmt="%.1f%%", padding=3)
    style(axes[0], "Aid Coverage", "", "% of households with ≥1 aid event")
    sns.barplot(x=avg_events.index, y=avg_events.values, color="darkorange", ax=axes[1])
    axes[1].bar_label(axes[1].containers[0], fmt="%.2f", padding=3)
    style(axes[1], "Average Assistance Events per Household", "", "Events")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 83.
    monthly_don = donations.dropna(subset=["donation_date"]).set_index("donation_date").resample("MS")["amount_pkr"].sum()
    trend = pd.concat({"Donations received": monthly_don, "Aid value delivered": monthly_aid["value"]}, axis=1, sort=True).fillna(0)

    fig, axes = plt.subplots(1, 2, figsize=(17, 5))
    trend.plot(ax=axes[0])
    axes[0].yaxis.set_major_formatter(M_FMT)
    style(axes[0], "Monthly Donations vs Aid Value Delivered", "Month", "PKR")

    trend.cumsum().plot(ax=axes[1])
    axes[1].yaxis.set_major_formatter(M_FMT)
    style(axes[1], "Cumulative Donations vs Cumulative Aid Value", "Month", "PKR")
    plt.tight_layout()
    _save_figure()

    # Analysis section from notebook cell 85.
    aid_share = aid_counts / aid_counts.sum()
    cov_all = households["received_aid"].mean()
    poorest, least_poor = poverty_order[0], poverty_order[-1]

    insights = [
        f"{len(households):,} households registered; {cov_all:.1%} received at least one assistance event "
        f"({len(assistance):,} events, PKR {assistance['value'].sum() / 1e6:,.0f}M total value).",
        f"Most frequent aid type: {aid_counts.index[0]} ({aid_share.iloc[0]:.1%} of events); "
        f"highest total value: {aid_value.index[0]}.",
        f"Income is skewed (skew = {inc.skew():.2f}; mean PKR {inc.mean():,.0f} vs median {inc.median():,.0f}); use medians when reporting.",
        f"Coverage: {poorest} = {cov_poverty[poorest]:.1f}% vs {least_poor} = {cov_poverty[least_poor]:.1f}% "
        f"({'poorest group is reached more' if cov_poverty[poorest] > cov_poverty[least_poor] else 'review targeting: poorest group is reached less'}).",
        f"Donations: PKR {donations['amount_pkr'].sum() / 1e6:,.0f}M from {donations['donor_id'].nunique():,} donors; "
        f"top 10% of donors give {top10pct:.1%} (concentration risk).",
        f"Largest payment channel by value: {by_method.index[0]} ({by_method.iloc[0] / by_method.sum():.1%}).",
        f"Programs under 100% of target households: {(prog['reach_%'] < 100).sum()} of {prog['reach_%'].notna().sum()}.",
        f"Median verification lag: {lag.median():.0f} days; overall verified rate: {assistance['is_verified_num'].mean():.1%}.",
    ]
    for line in insights:
        print("-", line)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Create exploratory analysis charts and summaries")
    parser.add_argument("--input", type=Path, default=Path("data/cleaned"))
    parser.add_argument("--output", type=Path, default=Path("reports/eda"))
    args = parser.parse_args()
    run_eda(args.input, args.output)
