# IC-01 shared-avoidance power and storage study

These are conditional numerical results, not measured hardware or physical
qualification. The maintained candidate adopts the design and sizing parameters
in `battery1450.json`; `adoption.json` checks that identity natively after the edit.
The separate strict IC-01 appendage verdict remains false at its retained keel
aspect-ratio boundary. IC-02 retains its independent 1,300 Wh pack.

- `ic01-before.sysml` and `before.json`: preserved source and native input values.
- `battery1500-domain-failure.json`: completed, rejected 1,500 Wh trial. Energy
  and installation volume are positive, but the resistance model's displacement
  to waterline-length domain is exceeded. No limit was relaxed.
- `battery1450.json`: eight balanced, feasible operating cases and passing
  **challenge-profile** coupled screens. The legacy all-season field remains
  false; it is a different operating scope, not the adopted Gorge criterion.
- `upright.json`: prescribed-zero-heel, free-pitch hydrostatic comparison and
  native energy evaluation at the prior longer passage duration. Different
  optimized controls must not be interpreted as a speed gain caused by battery
  mass. The longer-duration check retains positive energy headroom.
- `ic01-adopted.sysml` and `adoption.json`: final source and native configuration,
  accounting and appendage results. Matching inputs do not transfer hardware
  qualification or earlier chronological mission results.

The two source ZIPs preserve the files used by their corresponding numerical
trials, including uncommitted model inputs. The recorded source digests were
checked against the ZIP contents after adoption. Source digests normalize CRLF;
`review-manifest.json` hashes archived files as raw bytes. These snapshots are
the execution provenance, rather than a claim that the working tree was a clean
Git revision. Local virtual environments are excluded.

Reproduction and the interrupted/failed receipt attempts are documented in
[the review](../../../reviews/avoidance-budget/README.md). The pinned runtime is
OpenSysML v0.13.0, commit `df402e904b2d227aef4718b908adcf3630241706`.
The scope excludes full acceptance, the chronological mission/casualty campaign,
hardware power/timing/detection evidence, and a globally optimal geometry search.
