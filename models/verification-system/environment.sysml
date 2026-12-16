package BlueDogSimulationEnvironment {
    private import ScalarValues::*;
    private import BlueDogSimulationInterfaces::*;
    doc /* Proposed shared environmental contracts for the existing Rust world
     * and C++ renderer. SI scalars and fixed vector order are explicit; these
     * declarations do not implement a wave solver or establish marine fidelity. */
    enum def WaveMethod { directionalSum; gerstner; spectralFFT; }
    enum def DepthModel { deepWater; finiteDepth; }
    enum def DynamicsLevel { steadyVPP; surgeSwayYaw; withRoll; sixDOF; distributedLoads; }
    item def WaveSystem {
        attribute significantHeightM : Real;
        attribute peakIntrinsicPeriodS : Real;
        attribute peakEnhancement : Real;
        attribute propagationToRadENU : Real;
        attribute spreadingExponent : Real;
        attribute frequencyMinHz : Real;
        attribute frequencyMaxHz : Real;
        attribute frequencyBins : Integer;
        attribute directionBins : Integer;
        attribute depthModel : DepthModel;
        attribute finiteDepthSpectrum : Boolean;
        attribute randomStreamId : String;
        doc /* One normalized directional spectrum, with angle measured from east
         * toward north. Local wind sea and remote swell are distinct systems.
         * Hs=4*sqrt(m0) describes spectral variance, not an individual crest.
         * Persist the realized components and PRNG identity, not just a seed.
         * Finite-depth dispersion and TMA spectral shaping are separate choices.
         * Fetch selects a justified input sea state; it is not inferred from a
         * plausible shoreline picture. No wave breaking/refraction credit. */
    }
    item def Definition {
        attribute definitionId : String;
        attribute seed : Integer;
        attribute generatorVersion : String;
        attribute randomAlgorithm : String;
        attribute method : WaveMethod;
        item systems : WaveSystem [0..*] ordered;
        item realizedComponents : Artifact;
        item geography : Artifact;
        item windCurrentHistory : Artifact;
        attribute localFrameId : String;
        attribute verticalDatum : String;
        attribute timeOrigin : String;
        attribute validFromNs : Integer;
        attribute validThroughNs : Integer;
        doc /* Immutable, content-identified inputs and realized phase/amplitude/
         * wavenumber/direction records shared by CPU queries and GPU rendering.
         * World coordinates are ENU metres at the WGS84 origin identified by the
         * geography manifest. Camera/body transforms remain explicit. Geography
         * records horizontal/vertical CRS, epoch, units, nodata, shoreline, depth
         * convention, resolution, accuracy, source hashes and redistribution
         * rights. Unknown bathymetry is absent, never inferred from land DEM. */
    }
    item def Query {
        attribute definitionId : String;
        attribute simulationTimeNs : Integer;
        attribute positionENU_m : Real [3] ordered nonunique;
        attribute frameId : String;
        doc /* Stateless arbitrary position/time query on a declared realization.
         * Elevation is above its mean-level datum; submerged z is relative to
         * that level. Queries outside space/time/depth/model validity fail
         * explicitly. No synchronous GPU readback drives the physical loop. */
    }
    item def Sample {
        item query : Query;
        attribute covered : Boolean;
        attribute unsupportedReason : String;
        attribute surfaceElevationM : Real [0..1];
        attribute surfaceGradient : Real [0..2] ordered nonunique;
        attribute upwardNormalENU : Real [0..3] ordered nonunique;
        attribute orbitalVelocityENU_mps : Real [0..3] ordered nonunique;
        attribute intrinsicFluidAccelerationENU_mps2 : Real [0..3] ordered nonunique;
        attribute currentENU_mps : Real [0..3] ordered nonunique;
        attribute windENU_mps : Real [0..3] ordered nonunique;
        attribute meanWaterDepthM : Real [0..1];
        doc /* Gradient order dEta/dEast,dEta/dNorth. Supplied vectors must be
         * complete and finite; partial multiplicities are invalid payloads.
         * Orbital water motion excludes mean current. Acceleration convention
         * is linear material acceleration following the declared background
         * current; fixed-point time derivatives are a different quantity.
         * A covered calm field contains observed zeros. Unsupported/missing
         * values remain absent. Dry land, blocked waves and insufficient depth
         * cannot yield an apparently valid zero-load sample. */
    }
    item def Fidelity {
        attribute dynamics : DynamicsLevel;
        attribute physicalWaveMethod : WaveMethod;
        attribute rendererBackend : String;
        attribute visualOnlyDetail : String;
        attribute admissibleClaims : String;
        attribute excludedClaims : String;
        attribute validationEvidence : String [0..*] ordered;
        doc /* Physical and optical detail are independently configurable. Visual
         * detail may be omitted from loads only after bounding its effect on
         * dynamics; it still matters to glint, horizon/target occlusion and
         * perception. A wave-following camera is not a solved hull response. */
    }
    part def SharedFieldRust {
        doc /* Rust-owned realization, local environmental queries and immutable
         * renderer coefficients. Reuse MarineSurfaceCalculations and existing
         * wave-performance calculations within their admitted domains. Add
         * finite-depth/phase-resolved behavior through native definitions and
         * independently checked numerical adapters, not copied game dynamics. */
    }
    dependency existingSea from SharedFieldRust to BlueDogSurfaceExecution::SeaHistory;
    dependency existingWind from SharedFieldRust to MarineSurfaceCalculations::WindSample;
    dependency existingOrbital from SharedFieldRust to MarineWavePerformanceCalculations::OrbitalVelocity;
    dependency existingScreen from SharedFieldRust to MarineSurfaceCalculations::WaveScreen;
    dependency existingPlant from Fidelity to BlueDogSimulationRequirements::closedLoopPlant;
    dependency sharedContract from Definition to BlueDogSimulationRequirements::sharedEnvironment;
}
