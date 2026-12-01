import Papa from 'papaparse';
import sampleLocationsCsv from '../examples/locations.csv?raw';
export { sampleLocationsCsv };

export type Row = {location_id:string; latitude:string; longitude:string; name:string; firm:string; excluded?:boolean};
export type Location = {location_id:string; latitude:number; longitude:number; name:string; firm:string};
export type Pair = {origin_id:string; destination_id:string; travel_time_minutes:number|null};
export type Link = {a:string; b:string; outbound:number; inbound:number};
export type Cluster = {id:number; members:string[]; isolated:boolean; max_pair_minutes:number|null; indirect_pairs:{a:string;b:string;reason:string}[]; links:Link[]};
export type Result = {clusters:Cluster[]; links:Link[]; missing_pairs:{a:string;b:string;directions:string[]}[]; asymmetric_pairs:Link[]; metadata:Record<string,unknown>};
export type Geo = {type:'FeatureCollection'; features:any[]; metadata:Record<string,unknown>};
export type TrafficZone = {city:string; name:string; bounds:[number,number,number,number]; speed_factors:Record<string,number>};
export type TrafficRegion = {city:string; urban_kmh:Record<string,number>; motorway_kmh:Record<string,number>;
 basis:string; reference_url:string};
export type Config = {mock:boolean; source:string; modes:string[]; routing_ready:boolean; routing_notice?:string; default_traffic_profile?:string;
 traffic?:{source:string; profiles:Record<string,string>; zones:TrafficZone[]; regions?:TrafficRegion[]}};
export type Matrix = {pairs:Pair[]; source:string; traffic_profile?:string; traffic_source?:string};

export const colors = ['#18877b','#d89145','#7d80b9','#c96f69','#428eb0','#839452'];
// One canonical sample file powers both the import download and the initial map.
export const demo:Row[] = parseLocations(sampleLocationsCsv);

export function issues(rows:Row[],row:Row):string[] {
 const errors:string[]=[];
 if(!row.location_id.trim()) errors.push('ID required');
 if(rows.filter(r=>!r.excluded && r.location_id.trim()===row.location_id.trim()).length>1) errors.push('Duplicate ID');
 if(!row.latitude.trim() || !Number.isFinite(Number(row.latitude)) || Math.abs(Number(row.latitude))>90) errors.push('Invalid latitude');
 if(!row.longitude.trim() || !Number.isFinite(Number(row.longitude)) || Math.abs(Number(row.longitude))>180) errors.push('Invalid longitude');
 return errors;
}
export function valid(rows:Row[]):Location[] {
 return rows.filter(r=>!r.excluded && !issues(rows,r).length).map(r=>({location_id:r.location_id.trim(),latitude:Number(r.latitude),longitude:Number(r.longitude),name:r.name,firm:r.firm}));
}
export function parseLocations(text:string):Row[] {
 const p=Papa.parse<Record<string,string>>(text.trim(),{header:true,skipEmptyLines:true,transformHeader:h=>h.trim().toLowerCase()});
 if(!p.meta.fields?.includes('latitude') || !p.meta.fields?.includes('longitude')) {
  const raw=Papa.parse<string[]>(text.trim(),{skipEmptyLines:true});
  if(!raw.errors.length && raw.data.length && raw.data.every(r=>r.length===2)) {
   if(raw.data.length>300) throw Error('Maximum 300 locations.');
   return raw.data.map((r,i)=>({location_id:String(i+1),latitude:r[0].trim(),longitude:r[1].trim(),name:'',firm:''}));
  }
  throw Error('Use location_id,latitude,longitude headers, or paste latitude,longitude on each line.');
 }
 if(p.errors.length) throw Error(p.errors[0].message);
 if(!p.meta.fields.includes('location_id')) throw Error('CSV is missing location_id.');
 if(p.data.length>300) throw Error('Maximum 300 locations.');
 return p.data.map(r=>({location_id:r.location_id||'',latitude:r.latitude||'',longitude:r.longitude||'',name:r.name||r.location_name||'',firm:r.firm||r.group||r.group_label||''}));
}
export function parsePairs(text:string,locations:Location[]):Pair[] {
 const p=Papa.parse<Record<string,string>>(text.trim(),{header:true,skipEmptyLines:true,transformHeader:h=>h.trim()});
 if(p.errors.length) throw Error(p.errors[0].message);
 if(!['origin_id','destination_id','travel_time_minutes'].every(k=>p.meta.fields?.includes(k))) throw Error('Required headers: origin_id,destination_id,travel_time_minutes.');
 const seen=new Set<string>();
 return p.data.map((r,i)=>{
  const a=r.origin_id.trim(),b=r.destination_id.trim(),key=JSON.stringify([a,b]);
  if(!locations.some(l=>l.location_id===a) || !locations.some(l=>l.location_id===b)) throw Error(`Row ${i+2}: unknown location ID.`);
  if(seen.has(key)) throw Error(`Row ${i+2}: duplicate directed pair.`);
  seen.add(key);
  const t=r.travel_time_minutes.trim()===''?null:Number(r.travel_time_minutes);
  if(t!==null && (!Number.isFinite(t)||t<0)) throw Error(`Row ${i+2}: time must be nonnegative or blank (unknown).`);
  return {origin_id:a,destination_id:b,travel_time_minutes:t};
 });
}
export async function api<T>(path:string,body?:unknown):Promise<T> {
 const response=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
 const data=await response.json();
 if(!response.ok) throw Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail));
 return data;
}
export function download(name:string,content:string,type:string) {
 const url=URL.createObjectURL(new Blob([content],{type}));
 const a=document.createElement('a'); a.href=url; a.download=name; a.click();
 setTimeout(()=>URL.revokeObjectURL(url),5000);
}
export function csvDownload(name:string,rows:Record<string,unknown>[]) {
 download(name,Papa.unparse(rows,{escapeFormulae:true}),'text/csv');
}
