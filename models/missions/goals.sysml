package BlueDogGoals {
        dependency challengeContribution from GorgeChallenge::transGorgeChallenge to environmentalSampling;
        doc /* Owner direction, 10 December 2026: Blue Dog supports affordable environmental sampling in the Columbia River system, especially learning about harmful algal blooms. Hawaii is not a project goal.*/
        part environmentalSampling {
                doc /* Develop affordable environmental sampling technologies for measurements that cannot be conducted remotely, to improve understanding of Columbia River system ecology, especially harmful algal blooms. This is a long-term development goal, not an allocated vessel requirement or a claim of scientific capability.*/
                attribute technologyObjective : ScalarValues::String = "Develop affordable technologies for in-situ measurements: measurements made at the water or on collected material that cannot be conducted remotely.";
                attribute ecologyObjective : ScalarValues::String = "Help learn more about the ecology of the Columbia River system, with particular emphasis on harmful algal blooms.";
                attribute challengeRole : ScalarValues::String = "Encourage technology development through the Gorge autonomous sailing challenge. A qualifying passage demonstrates the declared sailing task, not sampling capability or scientific validity.";
                attribute nextInvestigation : ScalarValues::String = "Develop a weeks-long river monitoring mission with data users: compare station-area retention and repeat transects using sail-only, hybrid, solar-electric and moored concepts on paired environmental histories; validate useful HAB/methane products and full campaign costs in a reference-supported pilot.";
                attribute evidenceNeeded : ScalarValues::String = "An identified sampling configuration and protocol; location/time/depth and calibration records as applicable; data-quality and sample-handling evidence; comparison with an independent reference method; measured deployment, servicing and analysis costs.";
                attribute openDecisions : ScalarValues::String = "Scientific users and measurement products, sampling locations/depths/frequency, accuracy and contamination controls, sensor versus collected-sample methods, payload interfaces/mass/power, affordability metric and threshold, and acceptance criteria remain unallocated.";
        }
    }
