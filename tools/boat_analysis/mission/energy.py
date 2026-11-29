"""Bind live mission observations to native energy and reserve calculations.

SysML owns accounting equations, capacity/floor behavior and reserve triggers.
Python retains the integrator's state and supplies elapsed intervals in seconds,
power in watts and stored energy in watt-hours. Absent recovery storage remains
None; zero placeholders cross the native boundary only behind explicit flags.
"""

from tools.boat_analysis.model.runtime import (
    action_outputs,
    load_model,
    numerical_value,
    scalar_calculation,
)

POLICY = "BlueDogMissionEnergy::"


class EnergyAccounting:
    """One mission's configuration bindings and immutable native model handle.

    The legacy energy vector orders capacity, initial energy, reserve, bus load,
    maneuver energy, solar peak power, efficiency and discharge efficiency.
    The efficiency slot means solar efficiency for the conceptual configuration
    and charging efficiency when a candidate storage record is present. These
    conventions have distinct native calculations. No result or mutable bank
    state is cached across calls; malformed native results fail at the boundary.
    """

    def __init__(self, inputs):
        self.model = load_model()
        energy = inputs["energy"]
        self.capacity_wh, self.solar_w = energy[0], energy[5]
        self.efficiency, self.discharge_efficiency = energy[6:8]
        self.candidate_storage = "storage" in inputs
        storage = inputs.get("storage", {})
        self.charge_limit_w = storage["maxChargeW"] if self.candidate_storage else 0.0
        self.self_loss_w = storage["selfDischargeW"] if self.candidate_storage else 0.0

    def _calculate(self, name, *arguments):
        """Require one native result for fresh scalar observations."""
        return numerical_value(
            scalar_calculation(self.model, POLICY + name, arguments=list(arguments))
        )

    def advance(
        self,
        stored_wh,
        load_w,
        solar_fraction,
        harvest_permitted,
        interval_s,
        recovery_wh,
        standby_w,
    ):
        """Return next main/recovery Wh for one externally chosen time interval."""
        outputs = numerical_value(
            action_outputs(
                self.model,
                POLICY + "Advance",
                inputs=dict(
                    candidateStorage=self.candidate_storage,
                    storedWh=stored_wh,
                    capacityWh=self.capacity_wh,
                    loadW=load_w,
                    solarW=self.solar_w,
                    solarFraction=solar_fraction,
                    harvestPermitted=bool(harvest_permitted),
                    chargeEfficiency=self.efficiency,
                    dischargeEfficiency=self.discharge_efficiency,
                    chargeLimitW=self.charge_limit_w,
                    selfLossW=self.self_loss_w,
                    intervalS=interval_s,
                    independentBankPresent=recovery_wh is not None,
                    recoveryWh=0.0 if recovery_wh is None else recovery_wh,
                    standbyW=standby_w,
                ),
            )
        )
        return (
            outputs["mainNextWh"],
            None if recovery_wh is None else outputs["recoveryNextWh"],
        )

    def withdraw(self, stored_wh, power_w, interval_s):
        """Return native remaining independent-bank Wh after a drift interval."""
        return self._calculate("WithdrawalWh", stored_wh, power_w, interval_s)

    def maneuver(self, stored_wh, withdrawal_wh):
        """Apply a native discrete maneuver withdrawal without hiding exhaustion."""
        return self._calculate("EventWithdrawalWh", stored_wh, withdrawal_wh)

    def essential_power(self, cause, independent_active, planner_essential_w, load_w):
        """Bind casualty and planner presence; return native essential demand in W."""
        return self._calculate(
            "EssentialPowerW",
            cause,
            bool(independent_active),
            planner_essential_w is not None,
            0.0 if planner_essential_w is None else planner_essential_w,
            load_w,
            self.discharge_efficiency,
        )

    def recovery_reserve_threatened(self, stored_wh, reserve_wh, standby_w, period_s):
        """Return the native independent-bank dispatch trigger for this interval."""
        return self._calculate(
            "RecoveryReserveThreatened", stored_wh, reserve_wh, standby_w, period_s
        )

    def main_reserve_threatened(
        self, stored_wh, reserve_wh, load_w, period_s, maneuver_wh
    ):
        """Return the native main-bank trigger including the declared maneuver allowance."""
        return self._calculate(
            "MainReserveThreatened",
            stored_wh,
            reserve_wh,
            load_w,
            self.discharge_efficiency,
            period_s,
            maneuver_wh,
        )
