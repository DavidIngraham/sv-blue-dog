"""Independent numerical oracles for inertia, point motion and hydrodynamic response."""

import numpy as np
import pytest


def test_uniform_tetrahedron_moments():
    """Check geometric integration against independent tetrahedron moments."""
    from tools.boat_analysis.hydrodynamics.inertia import distribution

    vertices = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]]], float)
    mass, first, second = distribution(vertices, [1], 2)
    assert mass == 2
    assert first == pytest.approx([0.5, 0.5, 0.5])
    assert np.diag(second) == pytest.approx([0.2, 0.2, 0.2])
    assert second[0, 1] == pytest.approx(0.1)


def test_motion_about_offset_origin_has_correct_point_velocity():
    """Compare offset-origin point velocity with an independent finite difference."""
    from tools.boat_analysis.environment.motion import point_motion

    pose = np.array([0.2, 0.13, -0.09, 0.4, -0.3, 0.2])
    point = [0.3, 0.1, 1.4]
    origin = [-0.1, 0, -0.3]
    position, velocity, _ = point_motion(point, pose, origin)
    later = pose.copy()
    later[:3] += pose[3:] * 1e-7
    assert (point_motion(point, later, origin)[0] - position) / 1e-7 == pytest.approx(
        velocity, abs=1e-7
    )


def test_capytaine_long_wave_heave_follows_surface():
    """Compare the hydrodynamic solver with the independent long-wave heave limit."""
    import capytaine as cpt
    from capytaine.bem.airy_waves import froude_krylov_force

    # Half-submerged unit sphere: waterplane area pi, displaced mass 2*pi*rho/3.
    mesh = cpt.mesh_sphere(radius=1.0, resolution=(12, 24))
    body = cpt.FloatingBody(mesh=mesh, name="heave_limit")
    body.add_translation_dof(name="Heave")
    body = body.immersed_part()
    solver = cpt.BEMSolver()
    omega = 0.15
    rho = 1000.0
    g = 9.80665
    radiation = solver.solve(
        cpt.RadiationProblem(
            body=body, omega=omega, radiating_dof="Heave", rho=rho, g=g
        ),
        keep_details=False,
    )
    diffraction = solver.solve(
        cpt.DiffractionProblem(
            body=body, omega=omega, wave_direction=0.0, rho=rho, g=g
        ),
        keep_details=False,
    )
    force = (
        diffraction.forces["Heave"] + froude_krylov_force(diffraction.problem)["Heave"]
    )
    z = (
        rho * g * np.pi
        - omega**2 * (rho * 2 * np.pi / 3 + radiation.added_mass["Heave"])
        - 1j * omega * radiation.radiation_damping["Heave"]
    )
    response = force / z
    assert response.real == pytest.approx(1.0, abs=0.05)
    assert abs(response.imag) < 0.05
