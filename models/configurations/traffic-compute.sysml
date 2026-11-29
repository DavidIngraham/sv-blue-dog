package BlueDogConfigurationTrafficCompute {
    private import ScalarValues::*;
    doc /* Traffic-compute trade, 28 November 2026. Study variants of IC-01,
     * not installed configurations or accepted sensor capabilities. SC-01 is the
     * existing optical hypothesis; no Nvidia installation is modeled in IC-01. */
    part context {
        attribute configuration : String = BlueDogConfigurationIC01::design.configurationId;
        attribute cameraCount : Real = BlueDogConfigurationSensingEquipment::fixedHighResolution.cameraCount;
        attribute cameraStreamingW : Real = BlueDogConfigurationSensingEquipment::fixedHighResolution.cameraStreamingHighW;
        attribute cameraEncodingW : Real = BlueDogConfigurationSensingEquipment::fixedHighResolution.cameraEncoderAllowanceW;
        attribute cameraInferenceW : Real = BlueDogConfigurationSensingEquipment::fixedHighResolution.cameraAiAllowanceW;
        attribute distributedHostW : Real = BlueDogConfigurationSensingEquipment::supportAllowances.hostLowW;
        attribute hubW : Real = BlueDogConfigurationSensingEquipment::supportAllowances.hubHighW;
        attribute aisW : Real = BlueDogConfigurationSensingEquipment::budgetBasis.aisSupplierMaxW;
        attribute conversionEfficiency : Real = BlueDogConfigurationSensingEquipment::supportAllowances.conversionEfficiency;
        attribute exposureHours : Real [3] ordered = (12,24,48);
        attribute centralComputeRailW : Real [6] ordered = (3,5,7.25,10,15,25);
        doc /* Common comparison: four streaming/encoding cameras, one hub and AIS.
         * Distributed case adds four on-camera AI allowances and the 3 W Pi
         * planning case. Central cases turn off that AI allowance and REPLACE the
         * Pi with a complete compute-rail demand. These are load hypotheses, not
         * measured operating limits. A 3 W compute point is deliberately demanding.
         * Rail points include host, NPU, memory/storage and cooling demand; no
         * manufacturer's chip-only rating is silently treated as that total.
         * Base mission electronics and wired wind remain; no replacement credit
         * without a reconciled bill of materials. Heating/cleaning, extra links,
         * independent recovery and unallocated loads remain outside this subtotal.
         * No harvesting credit in differential finite-exposure energy screen. */
        attribute referenceComputeRailW : Real = 15;
        attribute targetComputeRailW : Real = 5;
        attribute inferenceInputWidth : Real = 640;
        attribute tilesAcross : Real = 7;
        attribute tilesDown : Real = 5;
        attribute frameRatesHz : Real [2] ordered = (1,5);
        doc /* Workload probes, not camera-rate requirements: one resized inference
         * or a 7-by-5 non-overlapping 640-pixel tile grid per 4056-by-3040 image.
         * Edge tiles need padding; overlap, horizon restriction, extra networks
         * and tracking change demand. 1 Hz risk assessment does NOT establish
         * 1 Hz imaging adequacy. No detector or training dataset is selected. */
    }
    part qualcomm {
        attribute product : String = "QCS6490 / RB3 Gen 2 development platform";
        attribute denseTops : Real = 12;
        attribute concurrentCameras : Real = 5;
        attribute referenceInferenceMs : Real = 4.697;
        attribute boardTypicalW : Real = 3;
        attribute boardPublishedMaxW : Real = 7.25;
        attribute performanceAccepted : Boolean = false;
        attribute source : String = "https://www.qualcomm.com/internet-of-things/products/q6-series/qcs6490";
        attribute benchmark : String = "https://huggingface.co/qualcomm/YOLOv8-Detection/raw/main/README.md";
        attribute boardSource : String = "https://www.dfi.com/Uploads/DownloadCenter/561179fd-b968-4152-9948-706ec00c9faa/DFI%20EC900-QCS_Ultra%20Small%20Size%20System-Datasheet.pdf";
        doc /* Manufacturer model card retrieved 2026-11-28: YOLOv8-N 640x640,
         * QNN_DLC w8a8, QCS6490, 4.697 ms inference. Live benchmark changes:
         * retain source receipt; not capture-to-track latency or marine accuracy.
         * DFI EC900-QCS (different QCS6490 board, NOT RB3 power evidence) quotes
         * 3 W typical / 7.25 W max; workload conditions unspecified, mass TBD.
         * These independent sources cannot prove simultaneous power/performance.
         * Choose carrier/camera interface, qualify Linux QNN integration, actual
         * weights/precision/operator support, quantization and thermal throttling. */
    }
    part hailo {
        attribute product : String = "Hailo-8L plus PCIe host";
        attribute tops : Real = 13;
        attribute acceleratorTypicalW : Real = 1.5;
        attribute referenceBatchOneFps : Real = 201;
        attribute performanceAccepted : Boolean = false;
        attribute source : String = "https://hailo.ai/wp-content/uploads/2024/02/hailo8l_product_brief_1.2.pdf";
        attribute benchmark : String = "https://raw.githubusercontent.com/hailo-ai/hailo_model_zoo/master/docs/public_models/HAILO8L/HAILO8L_object_detection.rst";
        doc /* Manufacturer sources retrieved 2026-11-28. Typical 1.5 W is the
         * accelerator, NOT host/installation. YOLOv8n 640x640 batch-one 201 FPS,
         * compiler 2.20.0, i5-9400 host, PCIe Gen3 x4, room temperature.
         * This is not a Pi performance/power result. A Pi5/CM4/other PCIe host
         * replaces the Pi4B, whose normal exposed interfaces do not offer this
         * M.2 connection. Host preprocessing/postprocessing, link bandwidth,
         * supported compiled model and marine quantization accuracy need evidence. */
    }
    part nvidiaReference {
        attribute product : String = "Jetson Orin Nano Super reference";
        attribute advertisedTops : Real = 67;
        attribute publishedPowerLowW : Real = 7;
        attribute publishedPowerHighW : Real = 25;
        attribute performanceAccepted : Boolean = false;
        attribute source : String = "https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/";
        doc /* Published 7-25 W operating range motivates sensitivity points;
         * it does not establish installed bus power at any target workload.
         * No Nvidia workload benchmark is bound here. TOPS are not compared
         * across precisions/sparsity or used as detection evidence. */
    }
    dependency candidate from context to BlueDogConfigurationIC01::integration;
    dependency sensing from context to BlueDogConfigurationSensingEquipment::fixedHighResolution;
    dependency tracking from context to BlueDogRequirementsSafety::trafficTracking;
    dependency cadence from context to BlueDogRequirementsSafety::collisionAssessmentCadence;
    dependency deadline from context to BlueDogRequirementsSafety::avoidanceCommandDeadline;
    dependency primaryImplementation from context to BlueDogArchitecturePhysical::IC01Candidate::primaryObservation;
}
