"""
Long-horizon computational design for:

A Stability-Aware Decomposition Framework for Dynamic Vehicle-Ferry Loading
under Stochastic Arrivals

This script reproduces the long-horizon workload-normalized simulation used
for the manuscript's computational section.

Main features
-------------
- Four heterogeneous vehicle classes
- Upper- and lower-deck lane structures
- Lane-length constraints
- Deck eligibility
- Deck mass constraints
- Transverse balance limits
- Designated lower-deck lanes for articulated trucks
- Workload-normalized congestion weights
- 1,000 decision epochs
- 200-epoch warm-up
- 8 independent replications
- 95% Student-t confidence intervals
- CSV and PNG outputs

Important scope
---------------
The long-horizon simulation uses a fast stability-aware lane-insertion
heuristic rather than solving the exact MILP at every decision epoch. Every
generated loading plan is deterministically checked for the encoded physical
constraints. Therefore, the experiment supports long-run stability analysis
but does not establish exact optimization performance.
"""

from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t


# ============================================================
# 1. Output directory
# ============================================================

OUTPUT_DIR = Path("ferry_loading_long_horizon_outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. Vehicle classes and ferry configuration
# ============================================================

VEHICLE_LENGTH = np.array([4.5, 6.0, 10.0, 16.5], dtype=float)
VEHICLE_MASS = np.array([1.5, 3.5, 16.0, 36.0], dtype=float)
BASE_ARRIVAL_RATE = np.array([30.0, 11.0, 6.0, 4.0], dtype=float)

VEHICLE_CLASS_NAMES = [
    "Passenger car",
    "Van/minibus",
    "Rigid truck",
    "Articulated truck",
]

NUMBER_OF_CLASSES = len(VEHICLE_CLASS_NAMES)

UPPER_LANE_LENGTHS = np.full(5, 55.0)
LOWER_LANE_LENGTHS = np.full(6, 60.0)

UPPER_LANE_POSITIONS = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
LOWER_LANE_POSITIONS = np.array([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5])

UPPER_DECK_MASS_LIMIT = 120.0
LOWER_DECK_MASS_LIMIT = 240.0

UPPER_TRANSVERSE_MOMENT_LIMIT = 70.0
LOWER_TRANSVERSE_MOMENT_LIMIT = 180.0

# Articulated trucks may use only these lower-deck lanes.
RESTRICTED_LOWER_LANES = np.array(
    [True, False, True, False, True, False]
)

TOTAL_LANE_LENGTH = (
    UPPER_LANE_LENGTHS.sum() + LOWER_LANE_LENGTHS.sum()
)


# ============================================================
# 3. Workload-normalized congestion coefficients
# ============================================================

LENGTH_REFERENCE = VEHICLE_LENGTH.max()
MASS_REFERENCE = VEHICLE_MASS.max()
ARRIVAL_REFERENCE = BASE_ARRIVAL_RATE.mean()

PHYSICAL_WORKLOAD = (
    0.7 * (VEHICLE_LENGTH / LENGTH_REFERENCE)
    + 0.3 * (VEHICLE_MASS / MASS_REFERENCE)
)

QUEUE_WEIGHT = PHYSICAL_WORKLOAD / (
    BASE_ARRIVAL_RATE / ARRIVAL_REFERENCE
)

# Normalized operating-cost contribution used in the heuristic score.
OPERATING_BENEFIT = np.array([0.30, 0.47, 0.94, 1.52])


# ============================================================
# 4. Fast stability-aware lane-level allocation heuristic
# ============================================================

def allocate_vehicles(
    queue: np.ndarray,
    eta: float = 1.0,
) -> tuple[np.ndarray, float, bool]:
    """
    Construct one feasible loading plan.

    Parameters
    ----------
    queue:
        Current class-level queue vector.
    eta:
        Weight placed on the normalized operating contribution.

    Returns
    -------
    served:
        Number of vehicles served from each class.
    utilization:
        Used lane length divided by total lane length.
    feasible:
        Whether the final loading plan satisfies all encoded constraints.
    """
    queue = np.asarray(queue, dtype=int)
    served = np.zeros(NUMBER_OF_CLASSES, dtype=int)

    remaining_upper = UPPER_LANE_LENGTHS.copy()
    remaining_lower = LOWER_LANE_LENGTHS.copy()

    upper_mass = 0.0
    lower_mass = 0.0

    upper_moment = 0.0
    lower_moment = 0.0

    priority_score = QUEUE_WEIGHT * queue + eta * OPERATING_BENEFIT
    class_order = np.argsort(-priority_score)

    for vehicle_class in class_order:
        available = int(queue[vehicle_class])

        if available <= 0:
            continue

        # ----------------------------------------------------
        # Upper deck: passenger cars and vans only
        # ----------------------------------------------------
        if vehicle_class <= 1:
            while (
                available > 0
                and upper_mass + VEHICLE_MASS[vehicle_class]
                <= UPPER_DECK_MASS_LIMIT + 1e-9
            ):
                feasible_lanes = np.where(
                    remaining_upper + 1e-9
                    >= VEHICLE_LENGTH[vehicle_class]
                )[0]

                if feasible_lanes.size == 0:
                    break

                candidate_moments = (
                    upper_moment
                    + VEHICLE_MASS[vehicle_class]
                    * UPPER_LANE_POSITIONS[feasible_lanes]
                )

                feasible_lanes = feasible_lanes[
                    np.abs(candidate_moments)
                    <= UPPER_TRANSVERSE_MOMENT_LIMIT + 1e-9
                ]

                if feasible_lanes.size == 0:
                    break

                lane_score = (
                    remaining_upper[feasible_lanes]
                    - VEHICLE_LENGTH[vehicle_class]
                    + 0.05
                    * np.abs(
                        upper_moment
                        + VEHICLE_MASS[vehicle_class]
                        * UPPER_LANE_POSITIONS[feasible_lanes]
                    )
                )

                selected_lane = feasible_lanes[np.argmin(lane_score)]

                remaining_upper[selected_lane] -= VEHICLE_LENGTH[
                    vehicle_class
                ]
                upper_mass += VEHICLE_MASS[vehicle_class]
                upper_moment += (
                    VEHICLE_MASS[vehicle_class]
                    * UPPER_LANE_POSITIONS[selected_lane]
                )

                served[vehicle_class] += 1
                available -= 1

        # ----------------------------------------------------
        # Lower deck: all vehicle classes
        # ----------------------------------------------------
        while (
            available > 0
            and lower_mass + VEHICLE_MASS[vehicle_class]
            <= LOWER_DECK_MASS_LIMIT + 1e-9
        ):
            feasible_lanes = np.where(
                remaining_lower + 1e-9
                >= VEHICLE_LENGTH[vehicle_class]
            )[0]

            if vehicle_class == 3:
                feasible_lanes = feasible_lanes[
                    RESTRICTED_LOWER_LANES[feasible_lanes]
                ]

            if feasible_lanes.size == 0:
                break

            candidate_moments = (
                lower_moment
                + VEHICLE_MASS[vehicle_class]
                * LOWER_LANE_POSITIONS[feasible_lanes]
            )

            feasible_lanes = feasible_lanes[
                np.abs(candidate_moments)
                <= LOWER_TRANSVERSE_MOMENT_LIMIT + 1e-9
            ]

            if feasible_lanes.size == 0:
                break

            lane_score = (
                remaining_lower[feasible_lanes]
                - VEHICLE_LENGTH[vehicle_class]
                + 0.02
                * np.abs(
                    lower_moment
                    + VEHICLE_MASS[vehicle_class]
                    * LOWER_LANE_POSITIONS[feasible_lanes]
                )
            )

            selected_lane = feasible_lanes[np.argmin(lane_score)]

            remaining_lower[selected_lane] -= VEHICLE_LENGTH[
                vehicle_class
            ]
            lower_mass += VEHICLE_MASS[vehicle_class]
            lower_moment += (
                VEHICLE_MASS[vehicle_class]
                * LOWER_LANE_POSITIONS[selected_lane]
            )

            served[vehicle_class] += 1
            available -= 1

    used_lane_length = (
        TOTAL_LANE_LENGTH
        - remaining_upper.sum()
        - remaining_lower.sum()
    )

    feasible = bool(
        np.all(served <= queue)
        and np.all(remaining_upper >= -1e-8)
        and np.all(remaining_lower >= -1e-8)
        and upper_mass <= UPPER_DECK_MASS_LIMIT + 1e-8
        and lower_mass <= LOWER_DECK_MASS_LIMIT + 1e-8
        and abs(upper_moment)
        <= UPPER_TRANSVERSE_MOMENT_LIMIT + 1e-8
        and abs(lower_moment)
        <= LOWER_TRANSVERSE_MOMENT_LIMIT + 1e-8
    )

    utilization = used_lane_length / TOTAL_LANE_LENGTH

    return served, utilization, feasible


# ============================================================
# 5. One simulation replication
# ============================================================

def run_replication(
    demand_multiplier: float,
    replication: int,
    epochs: int = 1000,
    warmup: int = 200,
    eta: float = 1.0,
) -> tuple[dict, np.ndarray]:
    """
    Run one long-horizon simulation replication.
    """
    rng = np.random.default_rng(
        20260805
        + 10000 * replication
        + int(100 * demand_multiplier)
    )

    queue = np.zeros(NUMBER_OF_CLASSES, dtype=int)

    total_backlog = np.zeros(epochs)
    workload_backlog = np.zeros(epochs)
    class_backlog = np.zeros((epochs, NUMBER_OF_CLASSES))
    utilization = np.zeros(epochs)
    feasibility = np.zeros(epochs)

    for epoch in range(epochs):
        service, used_capacity, is_feasible = allocate_vehicles(
            queue,
            eta=eta,
        )

        arrivals = rng.poisson(
            BASE_ARRIVAL_RATE * demand_multiplier
        )

        queue = queue - service + arrivals

        total_backlog[epoch] = queue.sum()
        workload_backlog[epoch] = PHYSICAL_WORKLOAD @ queue
        class_backlog[epoch] = queue
        utilization[epoch] = used_capacity
        feasibility[epoch] = float(is_feasible)

    post_warmup = slice(warmup, epochs)

    result = {
        "rho": demand_multiplier,
        "replication": replication + 1,
        "average_backlog": total_backlog[post_warmup].mean(),
        "average_workload_backlog": (
            workload_backlog[post_warmup].mean()
        ),
        "average_class_1_backlog": (
            class_backlog[post_warmup, 0].mean()
        ),
        "average_class_2_backlog": (
            class_backlog[post_warmup, 1].mean()
        ),
        "average_class_3_backlog": (
            class_backlog[post_warmup, 2].mean()
        ),
        "average_class_4_backlog": (
            class_backlog[post_warmup, 3].mean()
        ),
        "queue_growth_rate": (
            total_backlog[-1] - total_backlog[warmup]
        ) / (epochs - warmup - 1),
        "average_utilization": (
            utilization[post_warmup].mean()
        ),
        "feasibility_rate": (
            feasibility[post_warmup].mean()
        ),
        "final_backlog": total_backlog[-1],
    }

    return result, total_backlog


# ============================================================
# 6. Confidence interval calculation
# ============================================================

def summarize_with_confidence_intervals(
    group: pd.DataFrame,
) -> pd.Series:
    """
    Calculate 95% Student-t confidence intervals.
    """
    sample_size = len(group)
    critical_value = t.ppf(0.975, sample_size - 1)

    summary = {}

    variables = [
        "average_backlog",
        "average_workload_backlog",
        "queue_growth_rate",
        "average_utilization",
        "feasibility_rate",
        "final_backlog",
    ]

    for variable in variables:
        mean = group[variable].mean()
        standard_deviation = group[variable].std(ddof=1)
        half_width = (
            critical_value
            * standard_deviation
            / np.sqrt(sample_size)
        )

        summary[f"{variable}_mean"] = mean
        summary[f"{variable}_ci_lower"] = mean - half_width
        summary[f"{variable}_ci_upper"] = mean + half_width

    return pd.Series(summary)


# ============================================================
# 7. Main experiment
# ============================================================

def main() -> None:
    epochs = 1000
    warmup = 200
    replications = 8
    eta = 1.0

    demand_multipliers = [0.85, 0.95, 1.00, 1.10]

    records = []
    trajectory_store = {
        rho: [] for rho in demand_multipliers
    }

    start_time = time.time()

    for rho in demand_multipliers:
        for replication in range(replications):
            record, trajectory = run_replication(
                demand_multiplier=rho,
                replication=replication,
                epochs=epochs,
                warmup=warmup,
                eta=eta,
            )

            records.append(record)
            trajectory_store[rho].append(trajectory)

    raw_results = pd.DataFrame(records)

    raw_results.to_csv(
        OUTPUT_DIR / "long_horizon_replications.csv",
        index=False,
    )

    summary = (
        raw_results
        .groupby("rho")
        .apply(
            summarize_with_confidence_intervals,
            include_groups=False,
        )
        .reset_index()
    )

    summary.to_csv(
        OUTPUT_DIR / "long_horizon_summary_with_ci.csv",
        index=False,
    )

    class_summary = (
        raw_results
        .groupby("rho", as_index=False)
        .agg(
            class_1_backlog=(
                "average_class_1_backlog",
                "mean",
            ),
            class_2_backlog=(
                "average_class_2_backlog",
                "mean",
            ),
            class_3_backlog=(
                "average_class_3_backlog",
                "mean",
            ),
            class_4_backlog=(
                "average_class_4_backlog",
                "mean",
            ),
        )
    )

    class_summary.to_csv(
        OUTPUT_DIR / "long_horizon_class_backlogs.csv",
        index=False,
    )

    # --------------------------------------------------------
    # Figure 1: queue trajectories
    # --------------------------------------------------------
    plt.figure(figsize=(9, 5.5))

    for rho in demand_multipliers:
        trajectory_matrix = np.vstack(
            trajectory_store[rho]
        )

        plt.plot(
            trajectory_matrix.mean(axis=0),
            label=fr"$\rho={rho:.2f}$",
        )

    plt.axvline(
        warmup,
        linestyle="--",
        linewidth=1,
    )

    plt.xlabel("Decision epoch")
    plt.ylabel("Mean total backlog")
    plt.title(
        "Long-horizon workload-normalized queue trajectories"
    )
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "figure_long_horizon_queues.png",
        dpi=300,
    )
    plt.close()

    # --------------------------------------------------------
    # Figure 2: queue-growth confidence intervals
    # --------------------------------------------------------
    growth_mean = summary[
        "queue_growth_rate_mean"
    ].to_numpy()

    growth_lower = summary[
        "queue_growth_rate_ci_lower"
    ].to_numpy()

    growth_upper = summary[
        "queue_growth_rate_ci_upper"
    ].to_numpy()

    growth_error = np.vstack(
        [
            growth_mean - growth_lower,
            growth_upper - growth_mean,
        ]
    )

    plt.figure(figsize=(7.5, 5.2))

    plt.errorbar(
        summary["rho"],
        growth_mean,
        yerr=growth_error,
        marker="o",
        capsize=4,
    )

    plt.axhline(0, linewidth=1)
    plt.xlabel(r"Demand multiplier $\rho$")
    plt.ylabel("Estimated queue-growth rate")
    plt.title(
        "Queue-growth estimates with 95% confidence intervals"
    )
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "figure_growth_rate_ci.png",
        dpi=300,
    )
    plt.close()

    # --------------------------------------------------------
    # Figure 3: average backlog confidence intervals
    # --------------------------------------------------------
    backlog_mean = summary[
        "average_backlog_mean"
    ].to_numpy()

    backlog_lower = summary[
        "average_backlog_ci_lower"
    ].to_numpy()

    backlog_upper = summary[
        "average_backlog_ci_upper"
    ].to_numpy()

    backlog_error = np.vstack(
        [
            backlog_mean - backlog_lower,
            backlog_upper - backlog_mean,
        ]
    )

    plt.figure(figsize=(7.5, 5.2))

    plt.errorbar(
        summary["rho"],
        backlog_mean,
        yerr=backlog_error,
        marker="o",
        capsize=4,
    )

    plt.xlabel(r"Demand multiplier $\rho$")
    plt.ylabel("Average total backlog")
    plt.title(
        "Average backlog with 95% confidence intervals"
    )
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "figure_backlog_ci.png",
        dpi=300,
    )
    plt.close()

    # --------------------------------------------------------
    # Console output
    # --------------------------------------------------------
    coefficient_table = pd.DataFrame(
        {
            "class": np.arange(
                1,
                NUMBER_OF_CLASSES + 1,
            ),
            "vehicle_type": VEHICLE_CLASS_NAMES,
            "physical_workload": PHYSICAL_WORKLOAD,
            "queue_weight": QUEUE_WEIGHT,
        }
    )

    print("\nWorkload-normalized congestion coefficients")
    print(coefficient_table.to_string(index=False))

    print("\nLong-horizon summary with 95% confidence intervals")
    print(summary.to_string(index=False))

    print("\nClass-specific average backlogs")
    print(class_summary.to_string(index=False))

    elapsed_time = time.time() - start_time

    print(
        f"\nCompleted in {elapsed_time:.2f} seconds."
    )

    print(
        f"Outputs saved to: {OUTPUT_DIR.resolve()}"
    )


if __name__ == "__main__":
    main()
