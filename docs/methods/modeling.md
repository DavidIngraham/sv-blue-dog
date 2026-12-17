# Reading the design through the model

**OOSEM:** Methods · [Maturity assessment](../current-assessment.md)

I want to be able to follow a design decision back to the mission that caused it. This is how I use SysML to keep requirements, rationale, architecture and verification connected in the [current assessment](../current-assessment.md). It starts with mission intent and ends with links that make later design decisions and test results easier to interpret.

For SC-01 I begin with a question about the river. If the boat visits a station but the reference instrument is offline, can I still compare the two sites? The [requirements](../requirements.md) keep the observation and its missing reference visible. The [verification plan](../validation-plan.md) identifies how I intend to check that behavior. A planned check tells me what evidence I still need.

## From the model to a design decision

Take a self-deployment trip. An investigator sets the first appointment and the operator reviews the reach. The controller must still protect the return. Those responsibilities meet at one decision about whether to release the next leg.

```sysml-view ScienceMethods::coverage direction=BT
package ScienceMethods {
    private import StandardViewDefinitions::*;
    view coverage : GeneralView {
        expose BlueDogSciencePassage::selfDeploy;
        expose BlueDogScienceRequirements::protectedReturn;
        expose BlueDogScienceRequirements::reachAdmission;
        expose BlueDogScienceRequirements::scheduledCoverage;
        expose BlueDogSciencePassage::access;
        expose BlueDogSciencePassage::reserve;
        expose BlueDogSciencePassage::gaps;
    }
}
```

A [paired calculation](../simulation-studies.md#can-the-boat-get-to-the-reach-and-back) can show that one direction is blocked, or that a feasible round trip misses the first slot. It cannot tell me whether the assumed progress is achievable in the chosen reach. That calls for [measurements in both directions](../validation-plan.md#can-the-boat-deploy-itself).

The [source list](../../models/science/sources.json) identifies the active design and its dependencies. The [study guide](../../reviews/README.md) separates design calculations, synthetic campaigns and field observations. The [historical model examples](../archive/methods/modeling.md) use a different objective and configuration.
