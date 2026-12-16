package BlueDogGoals {

        doc /* Owner direction, 10 December 2026: Blue Dog supports affordable environmental sampling in the Columbia River system, especially learning about harmful algal blooms. Hawaii is not a project goal.*/
        part environmentalSampling {
                doc /* Develop affordable environmental sampling technologies for measurements that cannot be conducted remotely, to improve understanding of Columbia River system ecology, especially harmful algal blooms. SC-01 allocates the first campaign. Product acceptance remains open.*/
                attribute technologyObjective : ScalarValues::String = "Develop affordable technologies for in-situ measurements: measurements made at the water or on collected material that cannot be conducted remotely.";
                attribute ecologyObjective : ScalarValues::String = "Help learn more about the ecology of the Columbia River system, with particular emphasis on harmful algal blooms.";
                attribute challengeRole : ScalarValues::String = "Archived technology demonstration only. No passage score or motor exclusion governs SC-01.";
                attribute nextInvestigation : ScalarValues::String = "Review the reference-supported repeated-transect pilot with a data user. Measure the installed load and close return, service and gap limits before departure.";
                attribute evidenceNeeded : ScalarValues::String = "An identified sampling configuration and protocol; location/time/depth and calibration records as applicable; data-quality and sample-handling evidence; comparison with an independent reference method; measured deployment, servicing and analysis costs.";
                attribute openDecisions : ScalarValues::String = "Scientific users and measurement products, sampling locations/depths/frequency, accuracy and contamination controls, sensor versus collected-sample methods, payload interfaces/mass/power, affordability metric and threshold, and acceptance criteria remain unallocated.";
        }
    }
