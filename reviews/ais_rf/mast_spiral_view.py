"""Bundle M1-V geometry with the existing wing viewer and reference equipment."""

import json
from shapely.geometry import Polygon
from .mast_spiral import D as straight


def main(D=straight):
    """Display the predicted bead envelope in assembled and exploded states."""
    sections = json.loads((D / "sections.json").read_text())
    for section in sections.values():
        inner = Polygon(section["outline"]).buffer(-0.4, join_style="mitre")
        section["cores"] = [
            list(p.exterior.coords) for p in getattr(inner, "geoms", [inner])
        ]
    page = (D.parent / "Explore.html").read_text(encoding="utf8")
    js = """
const profiles=__PROFILES__;
for(let k=meshes.length-1;k>=0;k--){
 const m=meshes[k];
 if(['Web','Mounts'].includes(m.userData.group)||m.name==='PETG_wall'){scene.remove(m);meshes.splice(k,1)}
}
for(const [letter,s] of Object.entries(profiles)){
 const path=points=>points.map(p=>new T.Vector2(...p));
 const shape=new T.Shape(path(s.outline));
 for(const inner of s.cores)shape.holes.push(new T.Path(path(inner)));
 let z=.248;
 for(let i=0;i<5;i++){
 const depth=(i===0||i===4)?s.end_height:s.height;
 const g=new T.ExtrudeGeometry(shape,{depth,bevelEnabled:false});
 g.translate(0,0,z);g.computeBoundingBox();
 const color=i%2?'#427f94':'#24657b';
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color,side:T.DoubleSide,transparent:true,opacity:.1,depthWrite:false}));
 m.name=letter+(i+1);
 m.userData={name:m.name,group:'Print',bounds:[g.boundingBox.min.toArray(),g.boundingBox.max.toArray()],shift:[letter==='A'?-35:35,0,(i-2)*33]};
 scene.add(m);meshes.push(m);
 if(s.sweeps){
   const v=[],indices=[];
   for(const track of s.sweeps)for(const [a,b] of [[2,3],[4,5]]){
     const start=v.length/3;
     for(const [f,x,...ys] of track){
       const k=v.length/3,h=z+depth*(i===4?1-f:f);
       for(const [dx,j] of [[-.41,a],[.41,a],[.41,b],[-.41,b]])v.push(x+dx,ys[j-2],h);
       if(k!==start)for(let j=0;j<4;j++){
         const u=k+j,w=k+(j+1)%4;
         indices.push(u-4,w-4,w,u-4,w,u);
       }
     }
   }
   const geo=new T.BufferGeometry();
   geo.setAttribute('position',new T.Float32BufferAttribute(v,3));
   geo.setIndex(indices);geo.computeVertexNormals();geo.computeBoundingBox();
   const rib=new T.Mesh(geo,new T.MeshStandardMaterial({color:i%2?'#189484':'#107082',side:T.DoubleSide,flatShading:true}));
   rib.name=m.name+' folds';
   rib.userData={name:rib.name,group:'Web',bounds:[geo.boundingBox.min.toArray(),geo.boundingBox.max.toArray()],shift:m.userData.shift};
   scene.add(rib);meshes.push(rib);
 }
 z+=depth
 }
}
"""
    page = page.replace(
        "let az,el,span,center",
        js.replace("__PROFILES__", json.dumps(sections)) + "let az,el,span,center",
    )
    page = (
        page.replace("Web:'Printed ribs',", "")
        .replace("Mounts:'Supports and guides',", "")
        .replace("Printed skin and ends", "Spiral walls and folds")
        .replace("Print only", "Exploded")
        .replace(
            "Before glass · PETG substrate",
            "A1–A5 left · B1–B5 right · end floors hidden",
        )
    )
    page = page.replace(
        "m.material.clippingPlanes=i===1?",
        """if(m.userData.shift)m.position.set(...(i===4?m.userData.shift:[0,0,0]));
 if(m.userData.shift&&m.name.endsWith("3")){
    m.scale.z=i===1?9.8/193.4:1;
    m.position.z=i===1?480.1-m.userData.bounds[0][2]*m.scale.z:0
 }
 if(i===4&&m.userData.group==='Print'&&!m.userData.shift)m.visible=false;
 m.material.clippingPlanes=i===1?""",
    )
    page = (
        page.replace("span=Math.max(h,w*", "span=Math.max(i===4?1300:h,w*")
        .replace("Mast installation", "Spiral print trial")
        .replace("BLUE DOG &nbsp; / &nbsp; M1", "BLUE DOG &nbsp; / &nbsp; M1-V")
    )
    page = page.replace(
        "Presets reset layers.",
        "Nominal 0.4 mm bead envelope. End openings shown after trimming. Equipment is reference only. New mounts required.",
    ).replace("Ribbed wing · root down", "M1-V · reference installation")
    page = (
        page.replace("490)]:[]", "490),new T.Plane(new T.Vector3(0,0,1),-480)]:[]")
        .replace(
            "Cut at 490 mm · looking toward root",
            "480–490 mm section · looking toward root",
        )
        .replace("h.point.z<=490", "(h.point.z<=490&&h.point.z>=480)")
        .replace("id==='Print'?12:10", "id==='Print'?(i===1?100:12):10")
    )
    if "sweeps" in sections["A"]:
        page = (
            page.replace("M1-V", "M1-X")
            .replace("Spiral print trial", "X-fold wing")
            .replace(
                "Print:'Spiral walls and folds'",
                "Print:'PETG skin and ends',Web:'Integral X folds'",
            )
            .replace("id==='Print'?100:50", "id==='Print'?(i===5?100:10):50")
            .replace(
                "<button>Glassed</button>",
                "<button>Glassed</button><button>X detail</button>",
            )
            .replace(
                "function preset(i){",
                """modes[6]=[110,-49,484,.055,.055,242,258,'A3 · integral rib returns'];
function preset(i){""",
            )
            .replace("cb.checked=i!==4||", "cb.checked=(i!==4&&i!==6)||")
            .replace("window.onresize=draw;preset(0)", "window.onresize=draw;preset(6)")
            .replace("0,1.5707,186", "0,1.34,186")
            .replace(
                "Nominal 0.4 mm bead envelope.",
                "Schematic folds. Hide the skin for a clear view of the X pattern.",
            )
        )
    (D / "Explore.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    import sys

    main(straight.parent / "x" if "--x" in sys.argv else straight)
