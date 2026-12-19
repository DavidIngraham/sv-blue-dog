//! Offline traceability declarations. Type-check anchors without bringing
//! string tables or reflection into the integration loop or board target.
use super::*;

/// Candidate-only approximations. Keep the published H1 registry unchanged.
pub fn installed() -> Value {
    use integrated::Equipment;
    macro_rules! link {
        ($part:literal,$method:ident,$signals:tt,$faults:tt) => {{
            let _ = Equipment::$method;
            json!({"path":$part,"symbol":concat!("Equipment::",stringify!($method)),
              "source":"river/integrated.rs","signals":$signals,"faults":$faults})
        }};
    }
    json!([
        link!("rotatingMast.ais",scan,{"integrated.reports":"count","integrated.healthy":"bool"},["silent","restart","two","near-far","unreported"]),
        link!("rotatingMast.gateway",interlock,{"integrated.link":"bool","integrated.uploaded":"count"},["mast","link","compound"]),
        link!("rotatingMast.wind",wind,{"integrated.wind_mps.0":"m/s","integrated.wind_mps.1":"m/s","integrated.wind_free_mps.0":"m/s","integrated.wind_free_mps.1":"m/s","integrated.wind_local_mps.0":"m/s","integrated.wind_local_mps.1":"m/s","integrated.wind_height_m":"m","integrated.wind_shear_ratio":"1","integrated.wind_layer_loss":"1","integrated.wind_tip_loss":"1","integrated.wind_wake_loss":"1","integrated.wind_valid":"bool","integrated.rejected_wind":"count"},["wind"]),
        link!("navigation",antenna,{"integrated.nav":"bool"},["compass","navigation"]),
        link!("deckSolar",step,{"integrated.solar_w":"W"},["shade"]),
        link!("core.pd1",step,{"integrated.bus_a":"A","integrated.pack_v":"V"},["short"]),
        link!("core.pd1.ps1",interlock,{"integrated.boot":"count","integrated.motion_latched":"bool"},["brownout","lockout"]),
        link!("wingDrive.s1",feed,{"worm.busW":"W"},["jam","axis"]),
        link!("rudderDrive.s1",feed,{"helm_drive.busW":"W"},["brake","axis"]),
        link!("instrument",observe,{"integrated.depth_m":"m","integrated.valid":"count"},["lab","calibration"]),
        link!("chassis.pumpSpace",step,{"integrated.pumped_l":"L","integrated.pump_wh":"Wh"},["pump","blocked","dry-run"])
    ])
}

pub fn catalog() -> Value {
    macro_rules! link {
        ($key:literal,$func:path,$file:literal,$ports:tt,$faults:tt) => {{
            let _ = $func;
            json!({"key":$key,"symbol":stringify!($func),"source":$file,
                "signals":$ports,"faults":$faults})
        }};
    }
    Value::Array(vec![
        link!("hull",Plant::loads,"river/plant.rs",{"p.2":"m","roll":"rad","forces_flu.flotation.force.2":"N"},[]),
        link!("compartments",ingress::StateLog::update,"river/ingress.rs",{"ingress.main_m3":"m³","ingress.steering_m3":"m³","ingress.inflow_m3_s":"m³/s","ingress.freeboard_m":"m"},["Leak","Barrier","Passive"]),
        link!("monitor",ingress::StateLog::sense,"river/ingress.rs",{"ingress.contact":"bool","ingress.depth_m":"m","ingress.watch_wh":"Wh"},["Disconnected","StuckDry","StuckWet"]),
        link!("ingress",ingress::StateLog::record,"river/ingress.rs",{"ingress.missed_slots":"count","ingress.powered":"bool","ingress.requested_ms":"ms"},["Link","Restart"]),
        link!("controller",Controller::step,"lib.rs",{"command.mode":"enum","command.fault":"enum","supervisor.enabled":"bool"},["Reserve"]),
        link!("navigation",Receiver::receive,"observation.rs",{"estimate.yaw":"rad","estimate.nav_valid":"bool"},["Dropout"]),
        link!("wind",World::wind,"river/world.rs",{"wind.0":"m/s","wind.1":"m/s"},[]),
        link!("battery",Simulation::advance,"river/main.rs",{"energy_j":"J","dynamic_power.watts.battery":"W"},["Reserve","Passive"]),
        link!("wing",worm::Drive::advance,"river/worm.rs",{"worm.busW":"W","encoder":"rad"},["Stuck"]),
        link!("helm",worm::Drive::advance,"river/worm.rs",{"helm_drive.busW":"W","rudder":"rad"},[]),
    ])
}
