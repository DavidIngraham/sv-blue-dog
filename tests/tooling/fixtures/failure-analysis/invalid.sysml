package InvalidTree {
    occurrence a : FailureAnalysis::Event;
    occurrence b : FailureAnalysis::Event;
    connection ab : CauseAndEffect::Causation connect a to b;
    connection ba : CauseAndEffect::Causation connect b to a;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose InvalidTree::*; }
}

package ExtraCause {
    occurrence a : FailureAnalysis::BasicEvent;
    occurrence b : FailureAnalysis::BasicEvent;
    occurrence loss : FailureAnalysis::OrGate { ref occurrence :>> inputs = a; }
    connection bl : CauseAndEffect::Causation connect b to loss;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose ExtraCause::*; }
}

package Inherited {
    part def Assembly { occurrence failure : FailureAnalysis::BasicEvent; }
    part assembly : Assembly;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose assembly; }
}

package Ambiguous {
    occurrence def Both :> FailureAnalysis::AndGate, FailureAnalysis::OrGate;
    occurrence both : Both;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose both; }
}

package DuplicateCause {
    occurrence a : FailureAnalysis::BasicEvent;
    occurrence loss : FailureAnalysis::OrGate { ref occurrence :>> inputs = a; }
    connection causeOne : CauseAndEffect::Causation connect a to loss;
    connection causeTwo : CauseAndEffect::Causation connect a to loss;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose DuplicateCause::*; }
}
package UnboundAlias {
    ref occurrence a : FailureAnalysis::BasicEvent;
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose a; }
}
package UnsupportedGate {
    occurrence a : FailureAnalysis::BasicEvent;
    occurrence loss : FailureAnalysis::Gate { ref occurrence :>> inputs = a; }
    view tree : FailureAnalysisDiagrams::FaultTreeView { expose UnsupportedGate::*; }
}
package FilteredExposure {
    occurrence a : FailureAnalysis::BasicEvent;
    view tree : FailureAnalysisDiagrams::FaultTreeView {
        filter @SysML::OccurrenceUsage;
        expose a;
    }
}
