//! Offline traceability declarations. Type-check anchors without bringing
//! string tables or reflection into the integration loop or board target.
use super::*;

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
