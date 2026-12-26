"""Show M1-C layer groups and printable tile boundaries in the offline M1 viewer."""

import json
from pathlib import Path

D = Path("projects/vessel/rig/mast/cad/capture")
B = Path("build/analysis/mast/capture")


def main(B=B, D=D):
    """Display the actual sheet solids, staggered joints and component seats."""
    models = json.loads((B / "view.json").read_text())
    design = json.loads((D / "design.json").read_text())
    models.update(
        paths={
            k: v
            for k, v in design["paths"].items()
            if k in ("LTE_bus", "GNSS_bus", "GH_four_wire")
        },
        cuts=design["cuts"],
    )
    page = (D.parent / "Explore.html").read_text(encoding="utf8")
    js = """
const tiles=__TILES__;
for(let k=meshes.length-1;k>=0;k--){
 const m=meshes[k];
 if(['Print','Web','Mounts'].includes(m.userData.group)||tiles.paths[m.name]){scene.remove(m);meshes.splice(k,1)}
}
for(const [name,path] of Object.entries(tiles.paths)){
 const p=parts.find(item=>item.name===name);
 for(let k=1;k<path.points.length;k++){
 const a=new T.Vector3(...path.points[k-1]),b=new T.Vector3(...path.points[k]),v=b.clone().sub(a);
 const g=new T.CylinderGeometry(path.radius,path.radius,v.length(),16);
 g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),v.normalize()));
 g.translate(...a.lerp(b,.5).toArray());
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color:p.color}));
 m.name=name;m.userData=p;scene.add(m);meshes.push(m);
 }}
for(const side of ['A','B']){
 for(let j=0;j<tiles.cuts[side].length-1;j++){
 const z=.248+tiles.cuts[side][j];
 for(const [type,v,f] of tiles[side+(j+1)]){
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));g.setIndex(f);
 g.translate(0,0,z);g.computeBoundingBox();g.computeVertexNormals();
 const group=type==='Skin'||type==='Closure'?'Print':type==='Sleeve'||type.endsWith('seat')?'Mounts':'Web';
 const color=group==='Print'?'#477f9c':group==='Mounts'?(type==='Sleeve'?'#ae753b':'#ec7932'):j%2?'#137d78':'#17617a';
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color,side:T.DoubleSide,flatShading:true}));
 m.name=side+(j+1)+' '+type;
 m.userData={group,name:m.name,bounds:[g.boundingBox.min.toArray(),g.boundingBox.max.toArray()],idx:j,type,side,shift:[side==='A'?-35:35,0,(j-2.8)*29]};
 scene.add(m);meshes.push(m);
 }

 }
}
"""
    page = page.replace(
        "let az,el,span,center",
        js.replace("__TILES__", json.dumps(models, separators=(",", ":")))
        + "let az,el,span,center",
    )
    page = page.replace(
        "function preset(i){",
        """modes[6]=[113,-45,300,-.16,.15,270,280,'A2 · continuous crossing sheets'];
modes[7]=[87,-33,465,-.32,.23,138,112,'A3 + A4 · N1 slides into the orange channels'];
modes[8]=[310,-40,172,-.20,.24,149,156,'B1 + B2 · LTE edge seats'];
modes[9]=[310,-40,790,-.22,.27,139,131,'B5 + B6 · GNSS edge seats'];
modes[10]=[140,-44,398,.04,1.2,115,156,'A2 · lay the wire in the two open notches'];
modes[11]=[302,-42,288,-.24,.30,142,155,'B2 + B3 · LTE flex seats'];
modes[12]=[300,-42,910,-.25,.24,130,142,'B6 + B7 · GNSS patch seats'];
function preset(i){""",
    ).replace(
        "cb.checked=i!==4||['Print','Web'].includes(cb.dataset.group);",
        "cb.checked=i<4||i===5||['Print','Web','Mounts'].includes(cb.dataset.group)||(i===7&&cb.dataset.group==='N1')||((i===8||i===9||i>=11)&&cb.dataset.group==='Aux')||(i===10&&cb.dataset.group==='Harness');",
    )
    page = page.replace(
        "m.material.clippingPlanes=i===1?",
        """if(m.userData.shift){
 const d=m.userData;
 m.position.set(...(i===4?d.shift:[0,0,0]));
 if(i===6||i===10)m.visible=m.visible&&d.idx===1&&d.side==='A';
 if(i>=7&&i!==10){
 const j=[3,1,5,0,2,6][i-7];
 m.visible=m.visible&&d.side===(i===7?'A':'B')&&(d.idx===j-1||d.idx===j);
 if(m.visible)m.position.z=d.idx===j?24:-24;
 }
 }
 m.material.clippingPlanes=i===1?""",
    )
    page = page.replace("span=Math.max(h,w*", "span=Math.max(i===4?1300:h,w*").replace(
        "range.value=i>=4?", "range.value=i>=6?5:i===4?12:i>=4?"
    )
    page = (
        page.replace("Printed ribs", "Solid X sheets")
        .replace("Supports and guides", "Sleeve and edge seats")
        .replace("Print only", "Exploded")
        .replace("Before glass · PETG substrate", "Six A sections · seven B sections")
    )
    page = page.replace(
        "<button>Glassed</button>",
        "<button>Glassed</button><button>X sheets</button><button>N1 joint</button><button>LTE joint</button><button>GNSS joint</button><button>Wire seat</button><button>LTE flex</button><button>GNSS patch</button>",
    )
    page = (
        page.replace("Mast installation", "X-sheet wing")
        .replace("BLUE DOG &nbsp; / &nbsp; M1", "BLUE DOG &nbsp; / &nbsp; M1-C")
        .replace("window.onresize=draw;preset(0)", "window.onresize=draw;preset(6)")
        .replace(
            "Presets reset layers.",
            "Joint views open the seam 48 mm. Assembly shows installed positions.",
        )
    )
    if D.name in ("crossing", "light"):
        page = (
            page.replace("M1-C", "M1-L" if D.name == "light" else "M1-D")
            .replace("X-sheet wing", "Crossing sheets")
            .replace("two open notches", "open notches")
            .replace("-.16,.15,270,280", "-.08,.07,265,263")
        )
        page = page.replace(
            "if(m.userData.shift){",
            """if(m.userData.type==='X sheets'){
          const alpha=i>=7?.17:1;
          m.material.transparent=alpha<1;m.material.opacity=alpha;m.material.depthWrite=alpha===1;
        }
        if(m.userData.shift){""",
        )
        page = page.replace(
            "<button>GNSS patch</button>",
            "<button>GNSS patch</button><button>LTE sheet</button><button>N1 sheet</button>",
        )
        page = page.replace(
            "function preset(i){",
            """modes[13]=[270,-51,93,1.32,-.52,237,150,'B1 · one sheet · LTE recess and loom passages'];
modes[14]=[54,-39,536,1.28,.48,227,163,'A4 · one sheet · N1 recess and dipole passage'];
function preset(i){""",
        )
        page = page.replace("if(i>=7&&i!==10)", "if(i>=7&&i!==10&&i<13)").replace(
            "i===9||i>=11", "i===9||i===11||i===12"
        )
        page = page.replace(
            "m.material.clippingPlanes=i===1?",
            """if(i>=13||m.userData.type==='Example')m.visible=m.userData.type==='Example'&&m.userData.side===(i===13?'B':'A')&&i>=13;
 m.material.clippingPlanes=i===1?""",
        ).replace(
            "m.visible=l.firstChild.checked",
            "m.visible=l.firstChild.checked&&(m.userData.type!=='Example'||m.visible)",
        )
    (D / "Explore.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    main()
