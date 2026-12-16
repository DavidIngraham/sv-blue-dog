"""Coupled geometric pose, buoyancy and native operating equations."""

from sysml_python.records import from_array
from sysml_python import execution_session
import json
import numpy as np
from numpy.typing import ArrayLike
from scipy.optimize import brentq
from tools.boat_analysis.geometry.vessel import build_geometry, ballast_geometry
from tools.boat_analysis.geometry.hydro import DisplacementBody, pose
from tools.boat_analysis.model.hydrostatic_mesh import equilibrium
from tools.boat_analysis.generated import (
    Design,
    Parameters,
    OperatingState,
    AeroCoefficients,
    HydroState,
)
from tools.boat_analysis.generated import mass, operation
from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.model.hydrostatic_mesh import MeshHydrostatics
from tools.boat_analysis.aerodynamics.polar import WingPolar
from tools.boat_analysis.geometry.hull import upright_hull_features, deck_area
from tools.boat_analysis.geometry.laminate import finite_skin_properties


def skin_triangles(t):
    """Extract exterior triangles from nondegenerate tetrahedra, merging shared faces."""
    volumes = np.abs(np.linalg.det(t[:, 1:] - t[:, :1])) / 6
    t = t[volumes > max(1e-20, volumes.max() * 1e-12)]
    vertices, inverse = np.unique(
        np.round(t.reshape(-1, 3), 12), axis=0, return_inverse=True
    )
    indices = inverse.reshape(-1, 4)
    faces = np.concatenate(
        [
            indices[:, triplet]
            for triplet in [[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]
        ]
    )
    unique, counts = np.unique(np.sort(faces, axis=1), axis=0, return_counts=True)
    return vertices[unique[counts == 1]]


def wet_area(triangles, height):
    """Return triangle area below the horizontal plane at height."""
    wet = triangles[:, :, 2] <= height
    full = triangles[np.all(wet, axis=1)]
    total = (
        np.linalg.norm(
            np.cross(full[:, 1] - full[:, 0], full[:, 2] - full[:, 0]), axis=1
        ).sum()
        / 2
    )
    for triangle in triangles[np.any(wet, axis=1) & ~np.all(wet, axis=1)]:
        polygon = []
        for a, b in zip(triangle, np.roll(triangle, -1, axis=0)):
            if a[2] <= height:
                polygon.append(a)
            if (a[2] < height < b[2]) or (b[2] < height < a[2]):
                polygon.append(a + (b - a) * (height - a[2]) / (b[2] - a[2]))
        if len(polygon) >= 3:
            poly = np.array(polygon)
            total += sum(
                np.linalg.norm(np.cross(poly[i] - poly[0], poly[i + 1] - poly[0])) / 2
                for i in range(1, len(poly) - 1)
            )
    return float(total)


class CoupledModel:
    """Combine generated mass/operating equations with geometry and hydrostatic solves.

    Construction reads prepared contracts and validates operating provenance. Small
    instance caches reuse candidate geometry and section properties; this object
    has mutable caches and should not be shared between concurrent solver workers."""

    def __init__(self, *, wing_shift=0.0, shaft_y=None, edge_radius=None):
        self._edge_radius = edge_radius
        self._wing_shift = wing_shift
        self._shaft_y = shaft_y
        self.mass = mass
        self.operation = operation
        self.hydro = MeshHydrostatics()
        self.polar = WingPolar()
        self.operating_contract = json.loads(
            (ROOT / ".tools/coupled-operation-contract.json").read_text()
        )
        validate(self.operating_contract["sourceHashes"])
        self.c = json.loads((ROOT / ".tools/coupled-contract.json").read_text())
        self.parameters = np.array(self.c["parameterValues"], dtype=float)
        self.last = None
        self.hull_reference = None
        self.section_cache = None

    def design_record(self, values: Design | ArrayLike) -> Design:
        """Accept a Design record or decode an array in generated field order."""
        return values if isinstance(values, Design) else from_array(Design, values)

    @property
    def assumptions(self) -> Parameters:
        """Return current parameter values as the generated Parameters record."""
        return from_array(Parameters, self.parameters)

    def candidate(self, x: Design | ArrayLike, resolution=4):
        """Return cached design, meshes, feature vectors, ballast centre, skin, and outlines."""
        d = self.design_record(x)
        density = self.assumptions.ballastDensity
        key = (d, resolution, density)
        if self.last is not None and key == self.last[0]:
            return self.last[1]
        g, v, outlines = build_geometry(
            d.to_mapping(),
            resolution,
            wing_shift=self._wing_shift,
            edge_radius=self._edge_radius,
            shaft_y=self._shaft_y,
        )
        bulb, center = ballast_geometry(
            d.ballast_kg / density, -d.bottom_depth_m - d.keel_span_m, resolution
        )
        g["ballast"] = bulb
        result = (d, g, v, center, skin_triangles(g["hull"]), outlines)
        self.last = (key, result)
        return result

    def configuration(self, x: Design | ArrayLike, trim: float, resolution=4):
        """Apply mast trim in radians and return posed bodies, mass data, and geometry inputs."""
        d, g, v, center, hull_skin, outlines = self.candidate(x, resolution)
        rotation = np.array(
            [
                [np.cos(trim), -np.sin(trim), 0],
                [np.sin(trim), np.cos(trim), 0],
                [0, 0, 1],
            ]
        )
        mast = np.array([d.mast_x_fraction * d.length_m, 0, d.deck_height_m])

        def transform(points):
            return ((np.asarray(points) - mast) * [1, -1, 1]) @ rotation.T + mast

        vectors = {name: a.copy() for name, a in v.items()}
        vectors["wing"][1:4] = transform(v["wing"][1:4])
        vectors["wing"][5:8] = transform(v["wing"][5:8])
        m = self.mass(
            design=d,
            geometry=np.r_[np.concatenate(list(vectors.values())), center],
            parameters=self.assumptions,
        ).to_mapping()
        bodies = [
            DisplacementBody(name, transform(body) if name == "wing" else body)
            for name, body in g.items()
        ]
        thicknesses = [m[name + "LaminateThickness"] for name in outlines]
        key = (d, resolution, tuple(thicknesses))
        if self.section_cache is None or self.section_cache[0] != key:
            sections = np.concatenate(
                [
                    finite_skin_properties(outlines[name], thickness)
                    for name, thickness in zip(outlines, thicknesses)
                ]
            )
            self.section_cache = (key, sections)
        return (
            bodies,
            m,
            np.r_[
                np.concatenate(list(vectors.values())),
                center,
                deck_area(g["hull"]),
                self.section_cache[1],
            ],
            hull_skin,
        )

    @execution_session()
    def at_state(
        self,
        x: Design | ArrayLike,
        state: OperatingState | ArrayLike,
        resolution=4,
        pitch_equilibrium=True,
    ):
        """Evaluate one coupled operating state, optionally solving pitch equilibrium.

        Return generated operating outputs plus pose and equilibrium residuals. State
        angles use the generated record's degree fields; geometry transforms convert
        them to radians internally. Numerical residuals remain available to callers."""
        d, g, v, center, hull_skin, outlines = self.candidate(x, resolution)
        p = self.assumptions
        if not isinstance(state, OperatingState):
            state = from_array(OperatingState, state)
        wind, up, foul, speed, heading, alpha, beta, delta, heel = (
            state.windSpeed_m_s,
            state.windward,
            state.foulingMultiplier,
            state.speed_m_s,
            state.windFrom_deg,
            state.incidence_deg,
            state.leeway_deg,
            state.rudder_deg,
            state.heel_deg,
        )
        awx = wind * np.cos(np.deg2rad(heading)) + speed * np.cos(np.deg2rad(beta))
        awy = wind * np.sin(np.deg2rad(heading)) - speed * np.sin(np.deg2rad(beta))
        # VSP X is LE->TE, Y span, Z section-normal. Wing span maps to boat +Z.
        # In the geometric x/section-height/span storage, flip height before yaw.
        reverse_flow = heading < 0
        trim = (
            np.pi
            - np.arctan2(awy, awx)
            + np.deg2rad(alpha)
            + (np.pi if reverse_flow else 0)
        )
        bodies, m, geometry, hull_skin = self.configuration(x, trim, resolution)
        cg = np.array([m["cgX"], m["cgY"], m["cgZ"]])
        mass = m["totalMass"]
        cache = {}

        def hydro_at(pitch):
            if pitch not in cache:
                cache[pitch] = equilibrium(
                    self.hydro, bodies, cg, mass, heel, pitch, density=p.waterDensity
                )
            return cache[pitch]

        pitch = 0.0
        if pitch_equilibrium:
            pitch = brentq(lambda a: hydro_at(a)["pitch_torque_Nm"], -20, 20, xtol=1e-6)
        h = hydro_at(pitch)
        wetted = wet_area(pose(hull_skin, heel, pitch), h["waterline_m"])
        aero = self.polar.evaluate(
            d.sail_AR, d.camber_scale, alpha, reverse_flow=reverse_flow
        )
        key = (d, resolution, p.waterDensity, p.ballastDensity, mass)
        if self.hull_reference is None or self.hull_reference[0] != key:
            upright = equilibrium(
                self.hydro, bodies, cg, mass, 0.0, 0.0, density=p.waterDensity
            )
            hull = next(b for b in bodies if b.name == "hull")
            features = upright_hull_features(hull.tetrahedra, upright["waterline_m"])
            self.hull_reference = (key, features)
        features = self.hull_reference[1]
        aero = from_array(AeroCoefficients, aero)
        hydro = from_array(
            HydroState, np.r_[h["waterline_m"], h["righting_Nm"], wetted, features]
        )
        result = dict(
            self.operation(
                design=d, parameters=p, state=state, aero=aero, mass=m, hydro=hydro
            )
        )
        result.update(
            {
                "pitch_deg": pitch,
                "waterline_m": h["waterline_m"],
                "wetted_m2": wetted,
                "mast_trim_deg": float(np.rad2deg(trim)),
                "mass_kg": mass,
                "mass_residual_kg": h["mass_residual_kg"],
                "pitch_residual_Nm": h["pitch_torque_Nm"],
            }
        )
        return result
