package BlueDogRegressionReferenceBenchmarks {
    private import BlueDogRegression::*;
    private import ScalarValues::*;
    private import SI::*;
    calc def Near {
        in actual : Real;
        in expected : Real;
        in absoluteTolerance : Real;
        in relativeTolerance : Real;
        return matches : Boolean = RealFunctions::abs(actual - expected) <= NumericalFunctions::max(absoluteTolerance, relativeTolerance * RealFunctions::abs(expected));
    }
}
