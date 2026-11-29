package BlueDogArchitectureContracts {
    private import BlueDogArchitecture::*;
    private import ScalarValues::*;
    doc /* Project allocation conventions, not a new relationship engine.
     * Primary/recovery label implementation paths, not automatic mode selection
     * or proof of independent operation. Each mapping is a provisional claim. */
    enum def ImplementationPath { primary; recovery; shared; }
    allocation def ContextMapping {
        end part context;
        end part logical;
        attribute scope : String;
    }
    abstract allocation def CandidateMapping {
        ref part configuration : MarineDesign::Design = BlueDogConfigurationIC01::design;
        attribute path : ImplementationPath;
        attribute scope : String;
        attribute configurationConsistent : Boolean =
            configuration == BlueDogArchitecturePhysical::ic01.configuration;
        doc /* Candidate mappings use the configuration bound by the physical
         * assembly. This checks agreement between descriptions, not a separate
         * frozen catalog of accepted design identities. */
    }
    allocation def IC01Responsibility :> CandidateMapping {
        end part logical;
        end part implementation;
    }
    allocation def IC01Exchange :> CandidateMapping {
        end occurrence logical;
        end occurrence implementation;
        doc /* Map a logical transfer to a candidate transfer. A common payload
         * definition preserves meaning; latency, arbitration, encoding and
         * installed protocol remain interface decisions, not implied by this link. */
    }
    allocation def IC01InternalExchange :> CandidateMapping {
        end occurrence logical;
        end part implementation;
        doc /* Interaction between responsibilities allocated to one controller.
         * This records an internal implementation obligation, not an existing
         * software call or measured scheduling/latency guarantee. */
    }
}
