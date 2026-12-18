package BlueDogMethaneDocuments {
    private import DocumentQueries::*;
    part def Comparison :> Document {
        attribute redefines title = "Methane observation approaches";
        part entries : Table { calc rows : BlueDogMethaneQueries::ConceptRegister; }
    }
    part def Feasibility :> Document {
        attribute redefines title = "Contribution, resources and validation";
        part entries : Table { calc rows : BlueDogMethaneQueries::FeasibilityRegister; }
    }
    part def Measurements :> Document {
        attribute redefines title = "Distinct gas and flux products";
        part entries : Table { calc rows : BlueDogMethaneQueries::AcquisitionRegister; }
    }
    part def Gaps :> Document {
        attribute redefines title = "Scoped methane gaps";
        part entries : Table { calc rows : BlueDogMethaneQueries::GapRegister; }
    }
    part def Sources :> Document {
        attribute redefines title = "Methane literature access";
        part entries : Table { calc rows : BlueDogMethaneQueries::SourceRegister; }
    }
}
