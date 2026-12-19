"""Shared free-design feasibility and minimum-length search.

The search uses coarse geometry and fixed-pitch hydrostatic screens for cost.
A candidate is not accepted as verified until finer, free-pitch replay succeeds.
"""

from sysml_python import execution_session
from .installation import assess_installation, require_installation
from tools.boat_analysis.evidence.records import (
    input_record,
    input_path,
    output_path,
    source_hashes,
)

import argparse, json, time
from types import SimpleNamespace
from dataclasses import fields
import numpy as np
from scipy.optimize import least_squares, minimize
from tools.boat_analysis.model.hydrostatic_mesh import equilibrium
from tools.boat_analysis.model.runtime import ROOT, load_model, scalar_calculation
from tools.boat_analysis.evidence.records import digest, validate


class Problem:
    """Expose normalized design and operating variables to the numerical optimizers.

    z is ordered as generated Design fields followed by one free-state vector per
    wind/direction/tack case. Physical values are lo + z * span. Equality residuals
    must approach zero; inequality margins must stay nonnegative. Geometry caches
    and retained best iterates are mutable and belong to one search instance."""

    def __init__(
        self, resolution=12, route_profile="challenge", overall_length_limit_m=None
    ):
        # Pure ranking and gradient checks run before combined model preparation.
        from tools.boat_analysis.model.vessel import CoupledModel
        from tools.boat_analysis.generated import (
            Design,
            OperatingState,
            structure,
            concept,
            route,
        )

        if route_profile not in ("challenge", "all-season"):
            raise ValueError("Unknown route profile")
        self.installation_context = "Reference"
        self.allocation_study = False
        self.route_profile = route_profile
        self.resolution = resolution
        # Numerical allowance for coarse fixed-pitch versus refined free-pitch VMG.
        self.model = CoupledModel()
        self.structure = structure
        self.concept = concept
        self.route = route
        self.context = self.model.operating_contract
        c = self.context
        self.overall_length_limit_m = (
            c["maximumOverallLengthM"]
            if overall_length_limit_m is None
            else float(overall_length_limit_m)
        )
        if not 0 < self.overall_length_limit_m <= c["maximumOverallLengthM"]:
            raise ValueError(
                "Design envelope must respect the challenge overall-length limit"
            )
        self.progress_reserve_m_s = c["progressSearchReserve"]
        self.require_east = c[
            "challengeRequiresEastProgress"
            if route_profile == "challenge"
            else "allSeasonRequiresEastProgress"
        ]
        # Native exports supply order and dimensions. The numerical algorithm still
        # defines its windward/leeward and both-tack coverage explicitly; the route
        # kernel currently accepts the existing six free operating-state fields.
        self.design_names = tuple(self.model.c["designNames"])
        self.parameter_names = tuple(self.model.c["parameterNames"])
        native_design_names = tuple(field.name for field in fields(Design))
        if self.design_names != native_design_names:
            raise ValueError(
                "Search design names must match the native Design record order"
            )
        fixed_state_names = ("windSpeed_m_s", "windward", "foulingMultiplier")
        full_state_names = tuple(field.name for field in fields(OperatingState))
        if full_state_names[: len(fixed_state_names)] != fixed_state_names:
            raise ValueError(
                "Search requires the native fixed operating context before free state fields"
            )
        self.state_names = tuple(
            name for name in full_state_names if name not in fixed_state_names
        )
        self.state_source_indices = tuple(
            full_state_names.index(name) for name in self.state_names
        )
        self.design_index = {name: i for i, name in enumerate(self.design_names)}
        self.parameter_index = {name: i for i, name in enumerate(self.parameter_names)}
        self.state_index = {name: i for i, name in enumerate(self.state_names)}
        self.length_index = self.design_index["length_m"]
        if len(self.parameter_index) != len(self.parameter_names):
            raise ValueError("Search parameter names must be unique")
        if len(self.model.parameters) != len(self.parameter_names):
            raise ValueError(
                "Search parameter values must match native parameter names"
            )
        self.design_count = len(self.design_names)
        self.state_count = len(self.state_names)
        if (
            len(c["designLower"]) != self.design_count
            or len(c["designUpper"]) != self.design_count
        ):
            raise ValueError("Search design bounds must match the native Design record")
        if (
            len(c["stateLower"]) != self.state_count
            or len(c["stateUpper"]) != self.state_count
        ):
            raise ValueError(
                "Search state bounds must match the native free OperatingState fields"
            )
        self.env = [
            (w, u, t) for w in c["windSpeeds"] for u in [True, False] for t in [1, -1]
        ]
        self.case_count = len(self.env)
        if not self.case_count:
            raise ValueError("Search requires at least one model wind speed")
        self.lo = np.r_[c["designLower"], np.tile(c["stateLower"], self.case_count)]
        self.hi = np.r_[c["designUpper"], np.tile(c["stateUpper"], self.case_count)]
        for i, (_, up, _) in enumerate(self.env):
            heading = (
                self.design_count
                + self.state_count * i
                + self.state_index["windFrom_deg"]
            )
            if not up:
                self.lo[heading], self.hi[heading] = c["leewardHeading"]
        self.span = self.hi - self.lo
        axes = self.model.polar.axes
        physical_knots = {
            self.design_index["sail_AR"]: axes[0],
            self.design_index["camber_scale"]: axes[1],
            **{
                self.design_count
                + self.state_count * i
                + self.state_index["incidence_deg"]: axes[2]
                for i in range(self.case_count)
            },
        }
        self.breakpoints = {
            i: (values - self.lo[i]) / self.span[i]
            for i, values in physical_knots.items()
        }
        self.last = None
        self.calls = 0
        self.start = time.time()
        self.best = None
        self.best_feasible = None
        self.best_infeasible = None
        self.derivatives = None
        self.design_cache = None
        self.checkpoint_path = ROOT / ".tools/coupled-search-progress.json"

    def installation_assessment(self, numerical_pass=False):
        """Bind actual solver budget inputs to the declared native equipment context."""
        return assess_installation(
            self.installation_context,
            allocation_study=self.allocation_study,
            numerical_pass=numerical_pass,
            parameters=dict(
                zip(self.parameter_names, self.model.parameters, strict=True)
            ),
        )

    def admit_search(self):
        """Reject unmatched or unclosed equipment before iterative numerical work."""
        return require_installation(
            self.installation_context,
            allocation_study=self.allocation_study,
            parameters=dict(
                zip(self.parameter_names, self.model.parameters, strict=True)
            ),
        )

    def design_data(self, x):
        """Cache mass, geometry, upright equilibrium, and coarse righting screens for a design."""
        if self.design_cache is not None and np.array_equal(x, self.design_cache[0]):
            return self.design_cache[1]
        k = self.model
        bodies, m, g, _ = k.configuration(x, 0, resolution=self.resolution)
        reference_mass = m.copy()
        cg = [m["cgX"], m["cgY"], m["cgZ"]]
        upright = equilibrium(
            k.hydro,
            bodies,
            cg,
            m["totalMass"],
            0,
            density=k.parameters[self.parameter_index["waterDensity"]],
        )
        righting = []
        for trim in np.deg2rad(self.context["coarseTrims"]):
            bodies, m, _, _ = k.configuration(x, trim, resolution=self.resolution)
            cg = [m["cgX"], m["cgY"], m["cgZ"]]
            for heel in self.context["coarseHeels"]:
                h = equilibrium(
                    k.hydro,
                    bodies,
                    cg,
                    m["totalMass"],
                    heel,
                    density=k.parameters[self.parameter_index["waterDensity"]],
                )
                righting.append(
                    h["righting_Nm"]
                    * np.sign(heel)
                    / (
                        m["totalMass"]
                        * k.parameters[self.parameter_index["gravity"]]
                        * 0.1
                    )
                )
        result = (reference_mass, g, upright, righting)
        self.design_cache = (np.array(x, copy=True), result)
        return result

    @execution_session()
    def evaluate(self, z):
        """Evaluate normalized variables, penalizing recognized invalid trial geometry.

        Return equality residuals under eq and inequality margins under ineq. Only
        known geometric failures after a successful evaluation become penalties;
        other errors propagate instead of being mistaken for solver infeasibility."""
        try:
            return self._evaluate(z)
        except ValueError as error:
            geometric = (
                "Insufficient enclosed displacement",
                "Waterline must cut",
                "f(a) and f(b) must have different signs",
            )
            if self.last is None or not any(
                str(error).startswith(text) for text in geometric
            ):
                raise
            # Invalid trial geometry is infeasible, never a resistance extrapolation.
            previous = self.last[1]
            return {
                "eq": np.full_like(previous["eq"], 1000.0),
                "ineq": np.full_like(previous["ineq"], -1000.0),
                "invalidGeometry": str(error),
            }

    def _evaluate(self, z):
        if self.last is not None and np.array_equal(z, self.last[0]):
            return self.last[1]
        physical = self.lo + z * self.span
        x = physical[: self.design_count]
        states = (
            physical[self.design_count :]
            .reshape(self.case_count, self.state_count)
            .copy()
        )
        for state, (_, _, tack) in zip(states, self.env):
            state[1:] *= tack
        k = self.model
        rows = []
        for state, (wind, up, _) in zip(states, self.env):
            rows.append(
                k.at_state(
                    x,
                    np.r_[wind, int(up), 1, state],
                    resolution=self.resolution,
                    pitch_equilibrium=False,
                )
            )
        reference_mass, g, upright, righting = self.design_data(x)
        from tools.boat_analysis.generated import AppendageLoads, Passage

        loads = AppendageLoads(
            **{
                name: max(row[name] for row in rows)
                for name in ("wingResultant", "keelResultant", "rudderResultant")
            }
        )
        margins = self.structure(
            design=x,
            parameters=k.parameters,
            mass=reference_mass,
            geometry=g,
            loads=loads,
            waterline=upright["waterline_m"],
        ).to_mapping()
        route = np.array(
            list(
                self.route(
                    water=[r["waterVMG"] for r in rows], states=states.ravel()
                ).values()
            )
        )
        west = np.array(
            list(
                self.route(
                    water=[r["waterVMG"] for r in rows],
                    states=states.ravel(),
                    policy=[*self.context["routeParameters"][:-1], 0.0],
                ).values()
            )
        )
        concept = self.concept(
            design=x,
            mass=reference_mass,
            geometry=g,
            passage=Passage(
                duration_h=max(west[5], route[5]) if self.require_east else west[5],
                averagePower_W=max(r["averagePower"] for r in rows),
            ),
        ).to_mapping()
        margins.update(
            {n: concept[n] for n in ("voyageEnergyMargin", "installationVolumeMargin")}
        )
        from tools.boat_analysis.geometry.vessel import operating_envelope

        envelope = operating_envelope(
            dict(zip(k.c["designNames"], x)),
            k.parameters[self.parameter_index["ballastDensity"]],
            self.resolution,
        )
        margins["overallLengthMargin"] = (
            self.overall_length_limit_m - envelope["sweptLengthM"]
        ) / self.overall_length_limit_m
        eq = np.array(
            [[r[n] for n in self.context["equilibriumOutputs"]] for r in rows]
        ).ravel()
        static_names = self.context["staticMarginOutputs"] + [
            self.context["peakMarginOutput"]
        ]
        operating = np.array([[r[n] for n in static_names] for r in rows])
        ineq = operating.ravel()
        route_reserve = (
            np.array([1.0, 1.0, 0.0])
            * self.progress_reserve_m_s
            / self.context["routeParameters"][5]
        )
        route_screens = [("westerly", west)] + (
            [("easterly", route)] if self.require_east else []
        )
        ineq = np.r_[
            ineq,
            (
                np.array(
                    [
                        [r[n] for n in self.context["resistanceMarginOutputs"]]
                        for r in rows
                    ]
                )
                - np.array(k.operating_contract["resistanceDomainReserve"])
            ).ravel(),
            list(margins.values()),
            np.concatenate([r[:3] - route_reserve for _, r in route_screens]),
            righting,
        ]
        self.constraint_names = (
            [f"case {i}: {n}" for i in range(self.case_count) for n in static_names]
            + [
                f"case {i}: {n} (search reserve)"
                for i in range(self.case_count)
                for n in self.context["resistanceMarginOutputs"]
            ]
            + list(margins)
            + [
                f"{direction} {n}"
                for direction, _ in route_screens
                for n in ["downstream progress", "upstream progress", "duration"]
            ]
            + [
                f"righting trim {trim:g}, heel {heel:g}"
                for trim in self.context["coarseTrims"]
                for heel in self.context["coarseHeels"]
            ]
        )
        result = {
            "eq": eq,
            "ineq": ineq,
            "design": x,
            "states": states,
            "rows": rows,
            "structure": margins,
            "route": route,
            "westerlyRoute": west,
            "righting": righting,
            "mass": reference_mass,
            "concept": concept,
            "envelope": envelope,
        }
        self.calls += 1
        merit = float(np.linalg.norm(np.r_[eq, np.minimum(ineq, 0)]))
        if self.best is None or merit < self.best[0]:
            self.best = (merit, np.array(z, copy=True))
        if (np.abs(eq).max() >= 1e-4 or ineq.min() <= -1e-4) and (
            self.best_infeasible is None or merit < self.best_infeasible[0]
        ):
            self.best_infeasible = (merit, np.array(z, copy=True))
        if (
            np.abs(eq).max() < 1e-4
            and ineq.min() > -1e-4
            and (
                self.best_feasible is None
                or x[self.length_index] < self.best_feasible[0]
            )
        ):
            self.best_feasible = (float(x[self.length_index]), np.array(z, copy=True))
        if self.calls % 40 == 0:
            print(
                f"{self.calls} calls, {time.time() - self.start:.0f}s, merit {merit:.5f}, best {self.best[0]:.5f}, L {x[self.length_index]:.3f}, min margin {ineq.min():.4f}",
                flush=True,
            )
            self.checkpoint_path.write_text(
                json.dumps(
                    {
                        "calls": self.calls,
                        "bestMerit": self.best[0],
                        "bestZ": self.best[1].tolist(),
                        "currentZ": np.asarray(z).tolist(),
                        "bestFeasibleZ": None
                        if self.best_feasible is None
                        else self.best_feasible[1].tolist(),
                        "bestInfeasibleZ": None
                        if self.best_infeasible is None
                        else self.best_infeasible[1].tolist(),
                    }
                )
                + "\n"
            )
        self.last = (np.array(z, copy=True), result)
        return result

    def objective_gradient(self, z, objective):
        """Use the same bounded, polar-aware stencil as the equilibrium constraints."""
        self.jacobians(z)
        return self.objective_derivatives[objective].copy()

    def jacobians(self, z):
        """Share a single differencing pass across constraints and frontier objectives."""
        if self.derivatives is not None and np.array_equal(z, self.derivatives[0]):
            return self.derivatives[1:]
        base = self.evaluate(z)

        def objectives(row):
            if "invalidGeometry" in row:
                return {"massKg": 1e12, "conditionalPassageHours": 1e12}
            if "mass" not in row:
                return {}
            return {
                "massKg": row["mass"]["totalMass"],
                "conditionalPassageHours": row["westerlyRoute"][5],
            }

        values = objectives(base)
        gradients = {k: np.empty(len(z)) for k in values}
        eq = np.empty((len(base["eq"]), len(z)))
        ineq = np.empty((len(base["ineq"]), len(z)))
        for i in range(len(z)):
            step = 1e-5 if z[i] <= 1 - 1e-5 else -1e-5
            knots = getattr(self, "breakpoints", {}).get(i, np.array([]))
            if step > 0 and np.any((knots > z[i] + 1e-12) & (knots < z[i] + step)):
                step = -step
            elif step < 0 and np.any((knots < z[i] - 1e-12) & (knots > z[i] + step)):
                step = -step
            trial = np.array(z, copy=True)
            trial[i] += step
            r = self.evaluate(trial)
            eq[:, i] = (r["eq"] - base["eq"]) / step
            ineq[:, i] = (r["ineq"] - base["ineq"]) / step
            bumped = objectives(r)
            for key, value in values.items():
                gradients[key][i] = (bumped[key] - value) / step
        self.objective_derivatives = gradients
        self.derivatives = (np.array(z, copy=True), eq, ineq)
        return eq, ineq

    def residual(self, z):
        """Concatenate equality residuals with only the violated inequality margins."""
        r = self.evaluate(z)
        return np.r_[r["eq"], np.minimum(r["ineq"], 0)]

    def residual_jacobian(self, z):
        """Stack equality derivatives and derivatives of currently violated inequalities."""
        r = self.evaluate(z)
        eq, ineq = self.jacobians(z)
        return np.vstack([eq, ineq * (r["ineq"] < 0)[:, None]])

    def initial(self):
        """Build a bounded normalized seed from archived inputs and current model defaults.

        Archived values are numerical starting guesses, not current acceptance evidence."""
        saved = input_record("coupled-fixed-design.json", purpose="initial_guess")
        x = np.array(
            [
                saved["design"].get(n, self.model.c["referenceDesign"][i])
                for i, n in enumerate(self.model.c["designNames"])
            ]
        )
        states = []
        for row in saved["cases"]:
            state = np.array(row["state"])[list(self.state_source_indices)]
            state[1:] *= row["tack"]
            states.extend(state)
        if len(states) != self.case_count * self.state_count:
            raise ValueError(
                "One reference state per discovered both-tack operating case required"
            )
        # Initial guesses only; all dimensions remain free in the solve.
        x[self.design_index["sail_AR"]] = 3.0
        x[self.design_index["wing_thickness_scale"]] = 1.2
        x[self.design_index["rudder_glass_kg_m2"]] = 0.6
        return np.clip((np.r_[x, states] - self.lo) / self.span, 1e-5, 1 - 1e-5)

    def feasible(self, z, tolerance=None):
        """Ask the model to screen numerical extrema; an omitted tolerance uses its declared default."""
        r = self.evaluate(z)
        arguments = [float(np.abs(r["eq"]).max()), float(r["ineq"].min())]
        if tolerance is not None:
            arguments.append(tolerance)
        return scalar_calculation(
            load_model(),
            "BlueDogAnalysisSizing::NumericalScreens::CoarseFeasible",
            arguments=arguments,
        )


def run(
    budget,
    resume=False,
    resolution=12,
    route_profile="challenge",
    *,
    allocation_study=False,
):
    """Search for a coarse feasible design and write the sizing report and checkpoints.

    budget bounds optimizer effort, not wall-clock time. resume reuses a compatible
    checkpoint; resolution controls geometry sampling. Reported coarse feasibility
    still requires refined replay before engineering acceptance."""
    require_installation(allocation_study=allocation_study)
    p = Problem(resolution, route_profile)
    p.allocation_study = allocation_study
    p.admit_search()
    initial = p.initial()
    checkpoint_hash = None
    if resume:
        checkpoint = ROOT / ".tools/coupled-search-progress.json"
        checkpoint_hash = digest(checkpoint)
        saved_checkpoint = json.loads(checkpoint.read_text())
        initial = np.array(
            saved_checkpoint.get("bestFeasibleZ") or saved_checkpoint["bestZ"]
        )
        if initial.shape != p.lo.shape or np.any(initial < 0) or np.any(initial > 1):
            raise ValueError("Incompatible numerical checkpoint")
    seed = initial.copy()
    # Geometrically consistent starting guess only; length remains free.
    physical = p.lo + initial * p.span
    _, _, geometry, _ = p.model.configuration(
        physical[: p.design_count], 0, resolution=resolution
    )
    needed = physical[p.design_index["panel_m2"]] / (
        p.model.parameters[p.parameter_index["panelCoverage"]] * geometry[51]
    )
    if needed > 1.001:
        physical[p.length_index] = min(
            p.hi[p.length_index], physical[p.length_index] * needed * 1.02
        )
        initial = (physical - p.lo) / p.span
    sources = [
        "tools/boat_analysis/geometry/laminate.py",
        "uv.lock",
        "tools/boat_analysis/optimization/search.py",
        "tools/boat_analysis/optimization/operating.py",
        "tools/boat_analysis/model/vessel.py",
        "libraries/sysml-python/sysml_python/execution.py",
        "tools/boat_analysis/model/hydrostatics.py",
        "tools/boat_analysis/geometry/hydro.py",
        "tools/boat_analysis/geometry/vessel.py",
        "tools/boat_analysis/geometry/hull.py",
        "tools/boat_analysis/aerodynamics/polar.py",
        "build/analysis/wing-polar-grid.json",
        "build/analysis/wing-geometry.json",
    ]
    hashes = {
        **p.model.c["sourceHashes"],
        **p.model.operating_contract["sourceHashes"],
        **source_hashes(sources),
        "models/analyses/sizing.sysml": digest(ROOT / "models/analyses/sizing.sysml"),
    }

    if np.abs(p.evaluate(initial)["eq"]).max() > 1e-4:
        from tools.boat_analysis.optimization.operating import solve_state

        current = p.evaluate(initial)
        states = []
        for state, (wind, up, tack) in zip(current["states"], p.env):
            row = solve_state(
                p.model,
                current["design"],
                wind,
                up,
                budget=20,
                tack=tack,
                resolution=resolution,
                initial_state=state,
                pitch_equilibrium=False,
            )
            signed = np.array(row["state"][3:])
            signed[1:] *= tack
            states.extend(signed)
        balanced = (np.r_[current["design"], states] - p.lo) / p.span
        if np.linalg.norm(p.residual(balanced)) < np.linalg.norm(p.residual(initial)):
            initial = balanced

    def stop_when_feasible(intermediate_result):
        if p.feasible(intermediate_result.x):
            raise StopIteration

    feasibility_initial = initial.copy()
    phase = (
        SimpleNamespace(
            x=initial,
            message="Saved initial guess passes freshly evaluated feasibility screens",
        )
        if p.feasible(initial)
        else least_squares(
            p.residual,
            initial,
            jac=p.residual_jacobian,
            bounds=(0, 1),
            diff_step=1e-4,
            max_nfev=budget,
            callback=stop_when_feasible,
            ftol=1e-7,
            xtol=1e-7,
            gtol=1e-7,
        )
    )
    best = (
        phase.x
        if np.linalg.norm(p.residual(phase.x)) <= p.best[0] + 1e-8
        else p.best[1]
    )
    constraints = [
        {
            "type": "eq",
            "fun": lambda z: p.evaluate(z)["eq"],
            "jac": lambda z: p.jacobians(z)[0],
        },
        {
            "type": "ineq",
            "fun": lambda z: p.evaluate(z)["ineq"] + 1e-8,
            "jac": lambda z: p.jacobians(z)[1],
        },
    ]
    feasibility_sqp_message = None
    if not p.feasible(best):
        anchor = np.array(best, copy=True)
        feasibility_sqp = minimize(
            lambda z: 0.5 * np.sum((z - anchor) ** 2),
            anchor,
            method="SLSQP",
            jac=lambda z: z - anchor,
            bounds=[(0, 1)] * len(anchor),
            constraints=constraints,
            options={"maxiter": budget, "ftol": 1e-8},
        )
        feasibility_sqp_message = str(feasibility_sqp.message)
        if p.feasible(feasibility_sqp.x):
            best = feasibility_sqp.x
    message = "Feasibility phase did not satisfy all screens"
    last_attempt = None
    repair_message = None
    if p.feasible(best):
        length_gradient = np.zeros(len(best))
        length_gradient[p.length_index] = p.span[p.length_index]
        result = minimize(
            lambda z: p.lo[p.length_index] + z[p.length_index] * p.span[p.length_index],
            best,
            method="SLSQP",
            jac=lambda z: length_gradient.copy(),
            bounds=[(0, 1)] * len(best),
            constraints=constraints,
            options={"maxiter": budget, "eps": 1e-5, "ftol": 1e-4},
        )
        message = str(result.message)
        trial = p.evaluate(result.x)
        last_attempt = {
            "normalizedDesignAndStates": result.x.tolist(),
            "maxEquilibriumResidual": float(np.abs(trial["eq"]).max()),
            "minimumMargin": float(trial["ineq"].min()),
            "worstConstraints": sorted(
                zip(p.constraint_names, map(float, trial["ineq"])),
                key=lambda item: item[1],
            )[:12],
        }
        if p.feasible(result.x):
            best = result.x
        else:
            # Restore feasibility near the shorter trial; no design variable is frozen.
            repair = least_squares(
                p.residual,
                np.clip(result.x, 0, 1),
                jac=p.residual_jacobian,
                bounds=(0, 1),
                diff_step=1e-4,
                max_nfev=budget,
                callback=stop_when_feasible,
                ftol=1e-7,
                xtol=1e-7,
                gtol=1e-7,
            )
            repair_message = str(repair.message)
            if p.feasible(repair.x):
                best = repair.x
    if p.best_feasible is not None:
        best = p.best_feasible[1]
    elif p.best is not None:
        best = p.best[1]
    r = p.evaluate(best)
    validate(hashes)

    report = {
        "sourceHashes": hashes,
        "geometryResolution": resolution,
        "progressSearchReserve_m_s": p.progress_reserve_m_s,
        "budgetPerPhase": budget,
        "optimizerFtol": 1e-4,
        "energyConstraintScope": "Peak power and finite no-harvest passage allowance; chronological candidate replay required",
        "resistanceDomainReserve": p.model.operating_contract[
            "resistanceDomainReserve"
        ],
        "designBounds": dict(
            zip(
                p.model.c["designNames"],
                zip(p.lo[: p.design_count].tolist(), p.hi[: p.design_count].tolist()),
            )
        ),
        "design": dict(zip(p.model.c["designNames"], r["design"])),
        "stateRows": r["states"].tolist(),
        "operating": r["rows"],
        "structure": r["structure"],
        "concept": r["concept"],
        "route": r["route"].tolist(),
        "westerlyRoute": r["westerlyRoute"].tolist(),
        "rightingScreen": r["righting"],
        "mass": r["mass"],
        "maxEquilibriumResidual": float(np.abs(r["eq"]).max()),
        "minimumMargin": float(r["ineq"].min()),
        "coarseFeasible": p.feasible(best),
        "installationAssessment": p.installation_assessment(p.feasible(best)),
        "optimizerMessage": message,
        "feasibilityRestorationMessage": repair_message,
        "lastOptimizerAttempt": last_attempt,
        "worstConstraints": sorted(
            zip(p.constraint_names, map(float, r["ineq"])), key=lambda item: item[1]
        )[:12],
        "feasibilitySqpMessage": feasibility_sqp_message,
        "feasibilityMessage": str(phase.message),
        "calls": p.calls,
        "elapsed_s": time.time() - p.start,
        "normalizedDesignAndStates": best.tolist(),
        "qualified": False,
        "scope": "Delft upright untrimmed bare-hull regression with explicit coordinate screens; free hull-fullness exponent. Fixed-pitch screening search at the recorded geometry resolution; pending refined free-pitch and uncertainty replay. VSPAERO attached-flow only; independent provisional drag and lift caps. No claim of mission qualification or global optimum.",
    }
    report.update(
        routeProfile=p.route_profile,
        requiresEastProgress=p.require_east,
        probabilityWeighting="No calibrated mission distribution; separate native probability sensitivity, never averaged hard safety constraints.",
        resumed=resume,
        resumeCheckpointSha256=checkpoint_hash,
        seedNormalizedDesignAndStates=seed.tolist(),
        feasibilityInitialNormalizedDesignAndStates=feasibility_initial.tolist(),
    )
    output_path("coupled-sizing-search.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(
        "FINISHED",
        report["coarseFeasible"],
        report["design"]["length_m"],
        report["minimumMargin"],
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=40)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--resolution", type=int, default=12)
    parser.add_argument(
        "--route-profile", choices=["challenge", "all-season"], default="challenge"
    )
    parser.add_argument(
        "--allocation-study",
        action="store_true",
        help="Allow conditional sizing with open installation records",
    )
    args = parser.parse_args()
    run(
        args.budget,
        args.resume,
        args.resolution,
        args.route_profile,
        allocation_study=args.allocation_study,
    )
