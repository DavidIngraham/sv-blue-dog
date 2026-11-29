package BlueDogSurfaceExecution {
    private import ScalarValues::*;
    doc /* Executable memory and wake lifecycle for the synthetic surface-environment study. Sea height/period physics reuse MarineSurfaceCalculations. Numerical geometry, strip integration and hydrodynamic response remain external. No installed or environmental validation is implied.*/
    action def SeaHistory {
        doc /* Hourly directional sea memory for an explicitly supplied weather history. Wind-from angles become propagation angles in degrees; heights/fetch are metres, periods seconds and growth time hours. All historical directions persist internally, including unreported small components. Outputs use rowCounts to partition the flat component columns by hour. Empty weather is an empty history. This is the existing uncalibrated relaxation hypothesis, not a measured spectrum.*/
        in attribute windSpeedMps : Real [*] ordered nonunique;
        in attribute windFromDeg : Real [*] ordered nonunique;
        in attribute fetchM : Real;
        in attribute growthHours : Real;
        in attribute gravityMps2 : Real;
        in attribute reportMinHeightM : Real;
        out attribute admitted : Boolean;
        out attribute rowCounts : Integer [*] ordered nonunique;
        out attribute heightsM : Real [*] ordered nonunique;
        out attribute periodsS : Real [*] ordered nonunique;
        out attribute directionsDeg : Real [*] ordered nonunique;
        attribute stateH : Real [*] ordered nonunique;
        attribute stateT : Real [*] ordered nonunique;
        attribute stateD : Real [*] ordered nonunique;
        attribute nextH : Real [*] ordered nonunique;
        attribute nextT : Real [*] ordered nonunique;
        attribute target : Real [*] ordered nonunique;
        attribute direction : Real;
        attribute decay : Real;
        attribute componentH : Real;
        attribute componentT : Real;
        attribute matched : Boolean;
        attribute rowCount : Integer;
        first start;
        then action initialize {
            assign admitted := fetchM > 0 and growthHours > 0 and SequenceFunctions::size(windSpeedMps) == SequenceFunctions::size(windFromDeg);
            then assign stateH := ();
            then assign stateT := ();
            then assign stateD := ();
            then assign rowCounts := ();
            then assign heightsM := ();
            then assign periodsS := ();
            then assign directionsDeg := ();
        }
        then if admitted {
            assign decay := OpenSysMLMathFunctions::exp(-1/growthHours);
            then for hour : Integer in 1..SequenceFunctions::size(windSpeedMps) {
                assign direction := ((windFromDeg#(hour)+180)%360+360)%360;
                then assign target := MarineSurfaceCalculations::FetchSea((windSpeedMps#(hour),fetchM,gravityMps2));
                then assign nextH := ();
                then assign nextT := ();
                then assign matched := false;
                then if hour == 1 {
                    assign stateD := (direction);
                    then assign stateH := (target#(1));
                    then assign stateT := (target#(2));
                }
                then for component : Integer in 1..SequenceFunctions::size(stateD) {
                    assign componentH := stateH#(component)*RealFunctions::sqrt(decay);
                    then assign componentT := stateT#(component);
                    then if stateD#(component) == direction {
                        assign componentH := RealFunctions::sqrt(componentH*componentH+(1-decay)*target#(1)*target#(1));
                        then assign componentT := target#(2);
                        then assign matched := true;
                    }
                    then assign nextH := (nextH,componentH);
                    then assign nextT := (nextT,componentT);
                }
                then if not matched {
                    assign stateD := (stateD,direction);
                    then assign nextH := (nextH,RealFunctions::sqrt((1-decay)*target#(1)*target#(1)));
                    then assign nextT := (nextT,target#(2));
                }
                then assign stateH := nextH;
                then assign stateT := nextT;
                then assign rowCount := 0;
                then for component : Integer in 1..SequenceFunctions::size(stateD) {
                    if stateH#(component) > reportMinHeightM {
                        assign heightsM := (heightsM,stateH#(component));
                        then assign periodsS := (periodsS,stateT#(component));
                        then assign directionsDeg := (directionsDeg,stateD#(component));
                        then assign rowCount := rowCount+1;
                    }
                }
                then assign rowCounts := (rowCounts,rowCount);
            }
        }
        then done;
    }
    action def WakeStep {
        doc /* One observation of all nearby actors. Positions and radial propagation are external geometry. Native policy owns eligible classes, inclusive actor activity, one-shot creation, expiry and remembered encounter state. Array order is actor order; absent old expiry uses zero only behind activeBefore=false. Expiry is strict: a wake ending now is no longer active. No Kelvin wake or measured disturbance envelope is implied.*/
        in attribute actorNames : String [*] ordered nonunique;
        in attribute eligibleNames : String [*] ordered nonunique;
        in attribute startSeconds : Real [*] ordered nonunique;
        in attribute endSeconds : Real [*] ordered nonunique;
        in attribute rangeM : Real [*] ordered nonunique;
        in attribute seenBefore : Boolean [*] ordered nonunique;
        in attribute activeBefore : Boolean [*] ordered nonunique;
        in attribute expiryBefore : Real [*] ordered nonunique;
        in attribute seconds : Real;
        in attribute durationS : Real;
        in attribute radiusM : Real;
        out attribute admitted : Boolean;
        out attribute seenNext : Boolean [*] ordered nonunique;
        out attribute activeNext : Boolean [*] ordered nonunique;
        out attribute spawned : Boolean [*] ordered nonunique;
        out attribute expiryNext : Real [*] ordered nonunique;
        attribute created : Boolean;
        attribute expiry : Real;
        first start;
        then action initialize {
            assign admitted := SequenceFunctions::size(startSeconds) == SequenceFunctions::size(actorNames) and SequenceFunctions::size(endSeconds) == SequenceFunctions::size(actorNames) and SequenceFunctions::size(rangeM) == SequenceFunctions::size(actorNames) and SequenceFunctions::size(seenBefore) == SequenceFunctions::size(actorNames) and SequenceFunctions::size(activeBefore) == SequenceFunctions::size(actorNames) and SequenceFunctions::size(expiryBefore) == SequenceFunctions::size(actorNames);
            then assign seenNext := ();
            then assign activeNext := ();
            then assign spawned := ();
            then assign expiryNext := ();
        }
        then if admitted {
            for index : Integer in 1..SequenceFunctions::size(actorNames) {
                assign created := not seenBefore#(index) and SequenceFunctions::includes(eligibleNames,actorNames#(index)) and startSeconds#(index) <= seconds and seconds <= endSeconds#(index) and rangeM#(index) > 0 and rangeM#(index) <= radiusM;
                then assign expiry := if created ? seconds+durationS else expiryBefore#(index);
                then assign seenNext := (seenNext,seenBefore#(index) or created);
                then assign activeNext := (activeNext,(activeBefore#(index) or created) and expiry > seconds);
                then assign spawned := (spawned,created);
                then assign expiryNext := (expiryNext,expiry);
            }
        }
        then done;
    }
}
