"""Show M1-T layer groups and printable tile boundaries in the offline M1 viewer."""

import json
from .mast_truss import build, LAYOUTS, D, H, MM, LAYOUT, SHEET


def main():
    """Provide a section along the webs, an exploded stack and installed assembly."""
    models = {}
    for side, xs in zip("AB", LAYOUTS[LAYOUT]):
        for tag, h in [("cap", H + 0.2), ("full", H), ("tip", H + 0.2)]:
            components = []
            build(side, xs, h, MM["printedWall"], tag, components)
            models[side + tag] = components
    page = (D.parent / "Explore.html").read_text(encoding="utf8")
    js = """
const tiles=__TILES__;
for(let k=meshes.length-1;k>=0;k--){
 const m=meshes[k];
 if(['Print','Web','Mounts'].includes(m.userData.group)){scene.remove(m);meshes.splice(k,1)}
}
for(const side of ['A','B']){
 let z=.248;
 for(let j=0;j<5;j++){
 const tag=j===0?'cap':j===4?'tip':'full';
 for(const [type,v,f] of tiles[side+tag]){
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));g.setIndex(f);
 g.translate(0,0,z);g.computeBoundingBox();g.computeVertexNormals();
 const group=type==='Skin'||type==='Closure'?'Print':type==='Sleeve'?'Mounts':'Web';
 const color=group==='Print'?'#477f9c':group==='Mounts'?'#bc6e2b':j%2?'#137d78':'#17617a';
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color,side:T.DoubleSide,flatShading:true}));
 m.name=side+(j+1)+' '+type;
 m.userData={group,name:m.name,bounds:[g.boundingBox.min.toArray(),g.boundingBox.max.toArray()],idx:j,side,shift:[side==='A'?-35:35,0,(j-2)*34]};
 scene.add(m);meshes.push(m);
 }
 z+=tag==='full'?193.4:193.6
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
        """modes[6]=[113,-43,484,-.82,.29,303,260,'A3 · X webs and spar sleeve'];
modes[7]=[206,-46,484,.18,1.32,189,462,'A3 + B3 · open ends'];
function preset(i){""",
    ).replace(
        "cb.checked=i!==4||['Print','Web'].includes(cb.dataset.group);",
        "cb.checked=i<4||i===5||['Print','Web','Mounts'].includes(cb.dataset.group);",
    )
    page = page.replace(
        "m.material.clippingPlanes=i===1?",
        """if(m.userData.shift){
 m.position.set(...(i===4?m.userData.shift:[0,0,0]));
 if(i===6||i===7)m.visible=m.visible&&m.userData.idx===2&&(i===7||m.userData.side==='A');
}
 m.material.clippingPlanes=i===1?""",
    )
    page = page.replace("span=Math.max(h,w*", "span=Math.max(i===4?1330:h,w*").replace(
        "range.value=i>=4?", "range.value=i===6?6:i===4?14:i>=4?"
    )
    page = (
        page.replace("Printed ribs", "Integral X webs")
        .replace("Supports and guides", "Spar sleeve and ties")
        .replace("Print only", "Exploded")
        .replace("Before glass · PETG substrate", "Root to tip · five pairs")
        .replace(
            "<button>Glassed</button>",
            "<button>Glassed</button><button>X webs</button><button>Open ends</button>",
        )
    )
    page = (
        page.replace("Mast installation", "PETG truss wing")
        .replace("BLUE DOG &nbsp; / &nbsp; M1", "BLUE DOG &nbsp; / &nbsp; M1-T")
        .replace("window.onresize=draw;preset(0)", "window.onresize=draw;preset(6)")
        .replace(
            "Presets reset layers.",
            "The sleeve prints with A. Board mounts and joint seals remain open.",
        )
    )
    if SHEET:
        page = (
            page.replace("M1-T", "M1-S")
            .replace("PETG truss wing", "PETG sheet ribs")
            .replace("X webs", "Sheet ribs")
            .replace("Integral Sheet ribs", "Solid sheet ribs")
            .replace("-.82,.29,303,260", "-.66,.51,330,270")
            .replace(
                "The sleeve prints with A.", "The 0.84 mm ribs print with the skin."
            )
        )
    (D / "Explore.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    main()
