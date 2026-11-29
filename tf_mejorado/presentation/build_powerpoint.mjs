import fs from 'node:fs/promises';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
const {Presentation,PresentationFile}=await import(process.env.ARTIFACT_TOOL_ENTRY
 ? pathToFileURL(process.env.ARTIFACT_TOOL_ENTRY).href : '@oai/artifact-tool');

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
if(process.env.ARTIFACT_TOOL_ENTRY && !process.env.RUNTIME_NODE_MODULES)
 process.env.RUNTIME_NODE_MODULES=path.resolve(path.dirname(process.env.ARTIFACT_TOOL_ENTRY),'..','..','..');
const work=path.join(ROOT,'tmp',`pptx_build_${Date.now()}`);
await fs.mkdir(work,{recursive:true});
const data=JSON.parse(await fs.readFile(path.join(ROOT,'presentation','pptx_content.json'),'utf8'));
const presentation=Presentation.create({slideSize:{width:1280,height:720}});
const C={blue:'#245B85',orange:'#B75832',green:'#52775E',ink:'#23364A',gray:'#647789',line:'#DCE4EB'};
const font='Arial';
function text(slide,value,x,y,w,h,size=28,color=C.ink,bold=false){
 const box=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 box.text=value;box.text.style={fontFamily:font,fontSize:size,color,bold};return box;
}
function slide(title){
 const s=presentation.slides.add();s.background.fill='#FFFFFF';
 const i=presentation.slides.items.length;
 text(s,title,56,34,1168,90,42,C.blue,true);
 text(s,'Complex Networks · Surco y La Molina',56,674,950,24,16,C.gray);
 text(s,`${i}/12`,1162,674,70,24,16,C.gray);
 const n=data.notes[i-1];
 s.speakerNotes.text=`Diapositiva ${i}. Tiempo sugerido: ${Math.floor(n.start_seconds/60)}:${String(n.start_seconds%60).padStart(2,'0')} a ${Math.floor(n.end_seconds/60)}:${String(n.end_seconds%60).padStart(2,'0')}. Grabar con la voz del equipo.\n\n${n.text}\n\nFuentes: resultados CSV del proyecto; OSM © OpenStreetMap contributors, ODbL; Boeing y Ha (2024), doi:10.1016/j.tra.2024.104016; Kozhabek y Chai (2025), doi:10.1007/s41109-025-00707-w. Referencias adicionales y limitaciones en el artículo.`;
 return s;
}
function lines(s,items,x=68,y=168,w=1130,size=28,gap=64){
 items.forEach((v,i)=>text(s,v,x,y+i*gap,w,gap-8,size));
}
async function image(s,name,x,y,w,h){
 const bytes=await fs.readFile(path.join(ROOT,'results','figures',name+'.png'));
 s.images.add({blob:bytes,contentType:'image/png',alt:name.replaceAll('_',' '),fit:'contain',position:{left:x,top:y,width:w,height:h}});
}
function table(s,values,x,y,w,h,widths){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,values,columnWidths:widths});
 t.borders.assign({fill:C.line,width:1,style:'solid'});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){
  const cell=t.getCell(r,c);cell.text.style={fontFamily:font,fontSize:26,color:r===0?'#FFFFFF':C.ink,bold:r===0};
  cell.fill=r===0?C.blue:(r%2?'#F2F6F9':'#FFFFFF');
 }
 return t;
}
function curve(s,area,title,metric,x,y,w,h){
 const labels={random:'Aleatorio',degree:'Grado',betweenness:'Intermediación'};
 const colors={random:C.green,degree:C.blue,betweenness:C.orange};
 const series=[];
 for(const strategy of ['random','degree','betweenness']){
  const rows=data.curves.filter(r=>r.area===area&&r.strategy===strategy).sort((a,b)=>a.q-b.q);
  if(strategy==='random')for(const suffix of ['lo','hi'])series.push({name:suffix==='lo'?'P2,5 aleatorio':'P97,5 aleatorio',xValues:rows.map(r=>r.q*100),values:rows.map(r=>r[metric+'_'+suffix]),marker:{symbol:'none'},line:{fill:'#A4B9AA',width:1.2,style:'dashed'}});
  series.push({name:labels[strategy],xValues:rows.map(r=>r.q*100),values:rows.map(r=>r[metric+'_mean']),marker:{symbol:'none'},line:{fill:colors[strategy],width:2.7}});
 }
 return s.charts.add('scatter',{position:{left:x,top:y,width:w,height:h},title,titleTextStyle:{typeface:font,fontSize:22,bold:true,fill:C.ink},
  series,scatterOptions:{style:'line'},hasLegend:false,chartFill:'#FFFFFF',plotAreaFill:'#FFFFFF',
  xAxis:{min:0,max:50,majorUnit:10,title:{text:'Nodos retirados (%)',textStyle:{typeface:font,fontSize:18}},textStyle:{typeface:font,fontSize:16}},
  yAxis:{min:0,max:1,majorUnit:.2,textStyle:{typeface:font,fontSize:16},majorGridlines:{fill:C.line,width:.6,style:'solid'}}});
}
let s=slide('Robustez vial ante cortes');
text(s,'Santiago de Surco y La Molina',66,174,1135,68,39,C.ink,true);
text(s,'¿Cómo cambian la conectividad, los recorridos y el acceso a equipamientos?',66,265,1110,115,32);
text(s,'Joaquin Alonso Basas Requena\nJuan José Rodríguez Velásquez\nCesar Joaquin Alvarado Osorio',66,418,1100,125,26);
text(s,'UPC · Complex Networks · 2026-2 · 29 de noviembre de 2026',66,586,1100,36,22,C.gray);

s=slide('Continuidad comprobada del TP al TF');
table(s,[['Red conjunta','TP','TF'],['Nodos','6 599','6 696'],['Aristas dirigidas','15 375','15 500']],190,145,900,235,[450,225,225]);
lines(s,['Tres GraphML originales recuperados, con commit y hashes.','6 571 identificadores de nodo compartidos.','El TF usa fuente común, buffer de 1 km y todas las componentes.'],68,418,1140,27,56);
text(s,'Las diferencias no prueban por sí solas una evolución temporal.',68,605,1140,43,26,C.orange,true);
s.speakerNotes.text+='\nRepositorio TP: https://github.com/joako-baneado/robustez-vial-surco-lamolina · commit 0a1cfb55d61c175b5e62f868e1e7cbb1f82b58de.';

s=slide('Datos, territorio y equipamientos');
await image(s,'mapa_contexto',105,130,800,510);
lines(s,['OSM · drive','UTM 18S','4 hospital','26 police'],930,195,280,29,76);
text(s,'Las etiquetas y los accesos requieren revisión.',908,523,315,112,25,C.orange);

s=slide('Modelo dirigido y panel fijo de recorridos');
text(s,'G₀ = (V₀, E₀, ℓ)        ℓ(e) > 0',95,165,1100,72,38,C.blue,true);
text(s,'Eficiencia relativa = media(1 / distancia después)\n                                / media(1 / distancia inicial)',95,259,1090,115,31);
lines(s,['Intersección y tramo físico son cierres diferentes.','Dirección y alternativas paralelas se conservan en el modelo.','Un par desconectado aporta cero; el denominador permanece fijo.'],70,425,1140,27,62);

s=slide('Protocolo experimental');
lines(s,['Tres áreas derivadas de una única fuente común.','Treinta trayectorias aleatorias por área.','Grado e intermediación inicial: rankings estáticos.','96 trayectorias principales; panel OD de 48 por 32.','Daño entre 0 y 50 %, con mayor detalle al inicio.'],70,150,1140,30,78);
text(s,'Los percentiles muestran dispersión entre realizaciones, no un IC de la media.',70,585,1140,66,26,C.orange,true);

s=slide('Morfología y concentración de rutas mínimas');
await image(s,'mapa_centralidad',45,132,635,512);
lines(s,['Intersecciones/km²:\nSurco 103,78 · La Molina 46,03.','Extremos: 10,27 % y 16,90 %.','Intermediación: rutas potenciales;\nno flujo vehicular observado.','El top-20 cambia con la muestra.'],722,155,510,26,117);

for(const [metric,title,caption] of [
 ['scc_fraction','Fragmentación de la conectividad','Componente fuerte / N inicial: conectividad de ida y vuelta.'],
 ['efficiency_ratio','La eficiencia contradice la inferencia inicial','Intermediación: R_E = 0,179 en Surco y 0,254 en La Molina.']]){
 s=slide(title);
 ['conjunta','surco','molina'].forEach((area,i)=>curve(s,area,['Conjunta','Surco','La Molina'][i],metric,42+i*405,155,388,350));
 text(s,'Aleatorio: verde · Grado: azul · Intermediación: naranja',65,528,1150,40,23,C.gray);
 text(s,'Límites aleatorios P2,5–P97,5: trazo discontinuo.',65,571,1150,35,23,C.gray);
 text(s,caption,65,615,1150,42,26,C.orange,true);
}
s=slide('Sensibilidad del orden entre distritos');
table(s,[['Semilla OD','R_E Surco','R_E La Molina'],...data.panels],215,142,850,285,[280,285,285]);
lines(s,['Cuatro paneles ampliados independientes de 96 por 64.','El orden se invierte en uno de cuatro paneles.','Se reportan todas las semillas: no hay un ganador universal.'],70,459,1140,27,63);

s=slide('El borde territorial cambia las alternativas');
await image(s,'mapa_impacto',38,132,638,510);
text(s,'Surco · retiro aproximado del 5 %\npor intermediación',716,157,520,90,28,C.ink,true);
lines(s,['Núcleo: eficiencia 0,522.','Rutas por buffer: 0,686.','Mismos pares y mismos nodos\ninteriores retirados.'],716,285,500,27,87);
text(s,'1 km no incluye todos los desvíos metropolitanos.',716,570,500,70,25,C.orange,true);

s=slide('Acceso potencial a equipamientos');
for(const [i,kind,title] of [[0,'hospital','Hospitales OSM'],[1,'police','Seguridad OSM']]){
 const series=['surco','molina'].map(area=>{
  const rows=data.curves.filter(r=>r.area===area&&r.strategy==='betweenness').sort((a,b)=>a.q-b.q);
  return{name:area==='surco'?'Surco':'La Molina',xValues:rows.map(r=>r.q*100),values:rows.map(r=>r[kind+'_facility_reachable_mean']),marker:{symbol:'none'},line:{fill:area==='surco'?C.blue:C.orange,width:3}};
 });
 s.charts.add('scatter',{position:{left:55+i*590,top:152,width:568,height:355},title,titleTextStyle:{typeface:font,fontSize:24,bold:true},series,scatterOptions:{style:'line'},hasLegend:true,legend:{position:'bottom',textStyle:{typeface:font,fontSize:18}},
  xAxis:{min:0,max:50,majorUnit:10,title:'Nodos retirados (%)',textStyle:{typeface:font,fontSize:17}},yAxis:{min:0,max:1,majorUnit:.2,textStyle:{typeface:font,fontSize:17},majorGridlines:{fill:C.line,width:.6,style:'solid'}}});
}
text(s,'Orígenes fijos con algún equipamiento alcanzable.',65,539,1150,42,28);
text(s,'No es población cubierta, entrada verificada ni capacidad operativa.',65,600,1150,55,27,C.orange,true);

s=slide('Conclusiones y alcance');
lines(s,['La robustez depende de estrategia, muestra, indicador y borde.','Las simulaciones contrastan la hipótesis del TP sin forzarla.','Datos, hashes, código, pruebas y notebook hacen revisable la evidencia.','Las recomendaciones requieren verificación territorial.'],65,152,1147,29,89);
text(s,'Futuro: entradas verificadas, demanda, capacidades y recuperación.',65,537,1147,75,28,C.blue,true);
text(s,'Boeing y Ha (2024) · Kozhabek y Chai (2025) · Shang et al. (2022, IEEE)\nRossetti y Cazabet (2018, ACM) · Belogi y Mera (2022, SciELO)',65,615,1147,45,18,C.gray);

for(let i=0;i<presentation.slides.items.length;i++){
 const png=await presentation.export({slide:presentation.slides.items[i],format:'png',scale:1});
 await fs.writeFile(path.join(work,`slide_${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const candidate=path.join(work,'candidate.pptx');
await(await PresentationFile.exportPptx(presentation)).save(candidate);
const skill=process.env.PRESENTATIONS_SKILL_DIR;
const compatible=path.join(work,'candidate-excel-precision.pptx');
execFileSync(process.env.ARTIFACT_RUNTIME_PYTHON,[path.join(ROOT,'presentation','chart_precision.py'),candidate,compatible],{stdio:'pipe'});
const normalized=path.join(work,'candidate-with-workbooks.pptx');
execFileSync(process.env.ARTIFACT_RUNTIME_PYTHON,[path.join(skill,'container_tools','materialize_literal_chart_workbooks.py'),compatible,normalized,'--workspace',ROOT,'--receipt',path.join(work,'chart-workbooks.json')],{stdio:'pipe'});
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools','artifact_tool_utils.mjs')).href);
const finalPath=path.join(ROOT,'output','Presentacion_Robustez_Vial.pptx');
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:normalized,finalPath,
 pythonExecutable:process.env.ARTIFACT_RUNTIME_PYTHON,
 integrityValidatorPath:path.join(skill,'container_tools','inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(skill,'container_tools','inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
             '--require-native-table-slide','2','--require-native-table-slide','9'],
 explicitTotalSlideCount:12,requiredNativeTableOwnerSlides:[2,9],requiredNativeChartOwnerSlides:[7,8,11],
 fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
 receiptPath:path.join(work,'validation.json')});
console.log(JSON.stringify({finalPath,slides:12,result},null,2));
