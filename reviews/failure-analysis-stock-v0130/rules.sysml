library package AuditRules {
    private import SequenceFunctions::*;
    constraint def documentationRequired {
        in element : SysML::PartDefinition;
        not element.documentation->isEmpty()
    }
}
package RuleProbe {
    part def MissingDocumentation;
    part def Documented { doc /* This declaration has documentation. */ }
}
