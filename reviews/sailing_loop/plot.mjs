// Render the held-out matched counts. No dependency on the live simulation.
import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const file=name=>fileURLToPath(new URL(name,import.meta.url));
const {held}=JSON.parse(readFileSync(file("summary.json"),"utf8"));
const tests=[
  ["straight","Straight reach"],["rough","Rough water"],["beat","Upwind, adverse current"],
  ["opposed","Wind against current"],["crossing","Crossing vessel"],["jibe","Jibe"],
  ["rest","From rest"],["blind","Crossing, blind"]
];
const ink="#112e3b",teal="#086e77",orange="#ba531b",muted="#536873";
const svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1110" height="708" viewBox="0 0 1110 708" font-family="Segoe UI, sans-serif">',
  '<title>NR-01 course finishes and sampling coverage in eight scenarios</title>',
  '<rect width="1110" height="708" fill="#f7f8f6"/>'];
function label(x,y,value,size=16,color=ink,weight=400){
  svg.push(`<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${color}">${value}</text>`);
}
function strip(x,y,n,color){
  if(!Number.isInteger(n)||n<0||n>6)throw Error("Counts outside six-seed study");
  for(let i=0;i<6;i++)svg.push(`<rect x="${x+i*19}" y="${y}" width="15" height="10" rx="2" fill="${i<n?color:"#dae2e3"}"/>`);
  label(x+124,y+11,n,15,color,650);
}
label(38,40,"SV BLUE DOG     /     NR-01     /     HELD-OUT TRIALS",14,teal,700);
label(38,82,"Finishing a transect and sampling all six cells are separate outcomes",28,ink,650);
label(38,117,"Each bar counts runs out of six. The same seeds drive both controllers.",16,muted);
label(820,117,"■  Line",16,teal,650);
label(918,117,"■  Two-leg search",16,orange,650);
for(const [col,bracket,title] of [[0,"1.0","Nominal coefficients"],[1,"0.75","Weaker drive, more drag"]]){
  const x=316+col*390;
  label(x,160,title,20,ink,650);
  label(x,186,"Finished",15,muted,600);
  label(x+176,186,"All cells sampled",15,muted,600);
  tests.forEach(([name,legend],i)=>{
    const y=208+54*i;
    if(!col){
      svg.push(`<path d="M38 ${y-10}H1070" stroke="#d2dfe1"/>`);
      label(38,y+19,legend,17,ink,550);
    }
    for(const [row,policy,color] of [[0,"line",teal],[1,"ensemble",orange]]){
      const group=held[[name,bracket,policy].join("/")];
      if(group.runs!==6)throw Error("Unexpected cohort size");
      strip(x,y+row*16,group.outcomes.finish??0,color);
      strip(x+176,y+row*16,group.complete_coverage,color);
    }
  });
}
label(38,663,"Blind controls had 12 contacts at nominal drive and 12 near misses at reduced drive. Finishes give no safety credit.",16,ink,550);
label(38,689,"Synthetic 55 m reach · reduced bracket scales sail force by 0.75 and hull drag by 1.25 · sample eligibility only",15,muted);
svg.push("</svg>");
writeFileSync(file("comparison.svg"),svg.join("\n")+"\n");
