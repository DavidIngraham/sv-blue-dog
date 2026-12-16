package BlueDogWaveMonitoringAnalysis {
    private import ScalarValues::*;
    calc def Dispersion {
        doc /* x: local earth-frame period s, current along wave propagation m/s, ground velocity along propagation m/s, g. Deep-water dispersion on the positive-energy branch; local height is not shoaled. Returns k, intrinsic omega, signed encounter omega, discriminant. Nonpositive discriminant is outside domain, never a calm fallback. */
        in x : Real [4] ordered nonunique;
        attribute omega : Real = 2*TrigFunctions::pi/x#(1);
        attribute discriminant : Real = x#(4)+4*x#(2)*omega;
        attribute root : Real = RealFunctions::sqrt(NumericalFunctions::max(discriminant,0.000001));
        attribute sqrtK : Real = 2*omega/(root+RealFunctions::sqrt(x#(4)));
        attribute k : Real = sqrtK*sqrtK;
        attribute intrinsic : Real = RealFunctions::sqrt(x#(4)*k);
        attribute encounter : Real = omega-k*x#(3);
        return : Real [4] ordered nonunique;
        (k,intrinsic,encounter,discriminant)
    }
    calc def Aero {
        doc /* x: density, area, apparent-from body x/y m/s, incidence rad, lift slope, CL bound, profile CD, aspect ratio, efficiency, broadside CD (zero selects attached-lift mode). Fixed trim over cycle; Python supplies geometric incidence. Broadside mode has zero lift and CD proportional to sin(incidence)^2, an explicit uncalibrated separated-flow hypothesis. Attached coefficients outside incidence guard are diagnostics only. Returns body Fx,Fy,CL,CD,apparent speed. */
        in x : Real [11] ordered nonunique;
        attribute speed : Real = RealFunctions::sqrt(x#(3)*x#(3)+x#(4)*x#(4));
        attribute cl : Real = if x#(11)>0 ? 0 else NumericalFunctions::max(-x#(7),NumericalFunctions::min(x#(7),x#(6)*x#(5)));
        attribute cd : Real = x#(8)+cl*cl/(TrigFunctions::pi*x#(10)*x#(9))+x#(11)*TrigFunctions::sin(x#(5))*TrigFunctions::sin(x#(5));
        attribute scale : Real = 0.5*x#(1)*x#(2)*speed;
        attribute fx : Real = scale*(cl*x#(4)-cd*x#(3));
        attribute fy : Real = scale*(-cl*x#(3)-cd*x#(4));
        return : Real [5] ordered nonunique;
        (fx,fy,cl,cd,speed)
    }
    calc def LateralSupport {
        doc /* x: water speed, density, keel area, CL bound, keel span, efficiency, RMS side N, peak side N, peak heel Nm, roll stiffness, mean-heel limit rad. Common force scale limits side and heel authority; mean induced drag uses mean square side force. No yaw closure or sail-induced damping claim. */
        in x : Real [11] ordered nonunique;
        attribute pressure : Real = 0.5*x#(2)*x#(1)*x#(1);
        attribute sideScale : Real = NumericalFunctions::min(1,pressure*x#(3)*x#(4)/NumericalFunctions::max(x#(8),0.000000001));
        attribute heelScale : Real = NumericalFunctions::min(1,x#(10)*x#(11)/NumericalFunctions::max(x#(9),0.000000001));
        attribute scale : Real = NumericalFunctions::min(sideScale,heelScale);
        attribute induced : Real = scale*scale*x#(7)*x#(7)/NumericalFunctions::max(pressure*TrigFunctions::pi*x#(6)*x#(5)*x#(5),0.000000001);
        return : Real [2] ordered nonunique;
        (scale,induced)
    }
    calc def PropellerRetention {
        doc /* x: geometrically immersed disk fraction, forward projection of propeller axis, immersion exponent. Returns an uncalibrated effective-thrust fraction. This has no ventilation onset/recovery memory and does not predict torque. */
        in x : Real [3] ordered nonunique;
        attribute retained : Real = if x#(1)<=0 ? 0 else OpenSysMLMathFunctions::exp(x#(3)*OpenSysMLMathFunctions::ln(x#(1)))*NumericalFunctions::max(0,x#(2));
        return : Real;
        retained
    }
    calc def Balance {
        doc /* x: speed, bare quadratic resistance, rig factor, added wave resistance, available net sail thrust, mean geometric propeller retention, max commanded thrust, motor power coefficient. Returns residual N, bus W, used sail N, effective motor N, commanded motor N and full-capacity residual N. Retention affects delivered thrust but does not provide free motor energy. */
        in x : Real [8] ordered nonunique;
        attribute demand : Real = x#(2)*x#(3)*x#(1)*x#(1)+x#(4);
        attribute sail : Real = NumericalFunctions::min(demand,NumericalFunctions::max(0,x#(5)));
        attribute command : Real = NumericalFunctions::min(x#(7),NumericalFunctions::max(0,demand-sail)/NumericalFunctions::max(x#(6),0.000000001));
        attribute motor : Real = command*x#(6);
        attribute equivalent : Real = RealFunctions::sqrt(command/x#(2));
        attribute power : Real = x#(8)*equivalent*equivalent*equivalent;
        attribute residual : Real = sail+motor-demand;
        attribute capacityResidual : Real = NumericalFunctions::max(0,x#(5))+x#(7)*x#(6)-demand;
        return : Real [6] ordered nonunique;
        (residual,power,sail,motor,command,capacityResidual)
    }
    analysis def Assessment {
        subject system = BlueDogDockMission::system;
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "WaveMonitoringMechanismScreen";
            intendedUse = "Identify conditional assistance regions and useful physical experiments.";
            domain = "Declared regular-wave/current and linear-response guards; fixed direct headings, phase-averaged forces.";
            excludedUses = "Physical propulsion selection, nonlinear wave survival, accepted sampling quality or reliability probability.";
            evidenceNeeded = "Independent motion, apparent-wind, force, propulsion and sampling measurements on the installed configuration.";
        }
        in attribute configuration : String;
        in attribute waterSpeedMps : Real;
        in attribute groundProgressMps : Real;
        in attribute requestedSpeedMps : Real;
        in attribute motorW : Real;
        in attribute sailN : Real;
        in attribute motorN : Real;
        in attribute maximumTiltRad : Real;
        in attribute maximumAccelerationMps2 : Real;
        in attribute minimumHullClearanceM : Real;
        in attribute propellerRetention : Real;
        in attribute modelCovered : Boolean;
        in attribute observationEligible : Boolean;
        in attribute forceResidualN : Real;
        out attribute physicalEvidenceAccepted : Boolean = false;
        out attribute simultaneousThrust : Boolean = sailN>0 and motorN>0;
        objective consistency {
            require constraint { waterSpeedMps>=0 and waterSpeedMps<=requestedSpeedMps+0.001 }
            require constraint { motorW>=0 and sailN>=0 and motorN>=0 and propellerRetention>=0 and propellerRetention<=1 }
            require constraint { not observationEligible or modelCovered }
            require constraint { not modelCovered or RealFunctions::abs(forceResidualN)<=BlueDogWaveMonitoringConfiguration::Inputs.forceToleranceN }
        }
    }
    dependency configuration from Assessment to BlueDogWaveMonitoringConfiguration::study;
    dependency observations from Assessment to BlueDogDockMission::coverage;
    dependency motionCoverage from Assessment to BlueDogWaveMonitoringMission::coverage;
}
