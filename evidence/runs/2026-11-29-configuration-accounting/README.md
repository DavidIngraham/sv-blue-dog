# Configuration accounting evidence

`results.json` records native mass and 55-hour energy objectives for no-solar IC-01
and solar IC-03, plus a resistance geometry-domain preflight. `sources.zip` contains
the exact source files fingerprinted by that execution. `ic01-before.sysml` retains
the PV-equipped configuration before this change. No historical receipts were edited.

`geometry.json` is the external integration input projected into native SysML.
Its initial generation predates the final model annotations. The results receipt
revalidates those metrics against current CAD integration; mass equations and
equipment values execute natively. It is not a hardcoded expected mass result.

All five conditional accounting objectives pass. IC-03 fails the separate
resistance geometry-domain preflight at its proposed mass. Neither configuration
earns new sailing, full-route, sensing, recovery or physical qualification.
The strict appendage boundary also remains open. See the
[review](../../../reviews/configuration-accounting/README.md) for reproduction and
the [current assessment](../../../docs/current-assessment.md) for engineering scope.

Final validation is recorded separately when source descriptions change after
execution. The review manifest protects archive bytes; it does not assert a clean
Git revision, accepted physical evidence or full acceptance-suite coverage.
